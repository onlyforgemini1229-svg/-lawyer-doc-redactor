# -*- coding: utf-8 -*-
"""主窗口界面"""

import sys
from pathlib import Path
from typing import List, Optional

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QListWidget, QCheckBox, QGroupBox,
    QTextEdit, QFileDialog, QProgressBar, QMessageBox, QSplitter, QRadioButton, QButtonGroup
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from redaction.engine import RedactionEngine
from processors.word_processor import WordProcessor
from processors.pdf_processor import PDFProcessor
from config.settings import (
    DEFAULT_ENABLED_RULES,
    SUPPORTED_FORMATS
)
from utils.logger import logger, setup_logger


class DraggableListWidget(QListWidget):
    """支持拖拽的文件列表"""

    files_dropped = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.DragDropMode.DropOnly)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            files.append(path)
        self.files_dropped.emit(files)
        event.acceptProposedAction()


class RedactionWorker(QThread):
    """脱敏工作线程 - 支持暂停/终止"""
    progress = pyqtSignal(int)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    log_message = pyqtSignal(str)
    paused = pyqtSignal(bool)  # 暂停状态变化信号

    def __init__(self, files: List[Path], engine: RedactionEngine, enabled_rules: List[str], output_dir: Optional[Path] = None):
        super().__init__()
        self.files = files
        self.engine = engine
        self.enabled_rules = enabled_rules
        self.output_dir = output_dir
        self.processors = [
            WordProcessor(),
            PDFProcessor()
        ]
        # 控制标志
        self._is_paused = False
        self._is_stopped = False
        self._pause_condition = None  # 用于暂停的线程同步

    def pause(self):
        """暂停处理"""
        if not self._is_paused:
            self._is_paused = True
            self.paused.emit(True)
            self.log_message.emit("处理已暂停...")

    def resume(self):
        """恢复处理"""
        if self._is_paused:
            self._is_paused = False
            self.paused.emit(False)
            self.log_message.emit("处理已恢复...")

    def stop(self):
        """终止处理"""
        self._is_stopped = True
        self._is_paused = False  # 确保退出暂停状态
        self.log_message.emit("正在终止处理...")

    def _check_state(self):
        """检查处理状态（暂停/终止）"""
        from threading import Event
        if self._pause_condition is None:
            self._pause_condition = Event()

        while self._is_paused:
            self._pause_condition.wait(timeout=0.1)  # 每100ms检查一次
            if self._is_stopped:
                break

        return self._is_stopped  # 返回是否需要终止

    def run(self):
        """执行脱敏处理"""
        try:
            results = {
                'success': [],
                'failed': [],
                'total_matches': 0,
                'stopped': False
            }

            for i, file_path in enumerate(self.files):
                # 检查是否需要暂停/终止
                if self._check_state():
                    results['stopped'] = True
                    self.log_message.emit("处理已被用户终止")
                    self.finished.emit(results)
                    return

                self.log_message.emit(f"正在处理: {file_path.name}")
                self.progress.emit(int((i + 1) / len(self.files) * 100))

                # 找到合适的处理器
                processor = None
                for p in self.processors:
                    if p.can_process(file_path):
                        processor = p
                        break

                if processor is None:
                    self.log_message.emit(f"跳过不支持的文件: {file_path.name}")
                    continue

                # 确定输出目录
                if self.output_dir:
                    output_path = self.output_dir / f"【脱敏版】{file_path.name}"
                else:
                    output_path = file_path.parent / f"【脱敏版】{file_path.name}"

                # 执行处理
                try:
                    result = processor.process(file_path, output_path, self.engine, self.enabled_rules)
                except Exception as e:
                    # 捕获处理过程中的异常
                    import traceback
                    error_detail = traceback.format_exc()
                    self.log_message.emit(f"异常: {file_path.name} - {type(e).__name__}: {str(e)}")
                    self.log_message.emit(f"错误详情: {error_detail[:500]}")  # 只显示前500字符
                    results['failed'].append({
                        'path': str(file_path),
                        'error': f"{type(e).__name__}: {str(e)}"
                    })
                    continue

                if result.success:
                    results['success'].append(str(result.output_path))
                    results['total_matches'] += len(result.matches)

                    # 显示完成信息
                    self.log_message.emit(f"完成: {file_path.name} - 处理了 {len(result.matches)} 个敏感信息")
                else:
                    results['failed'].append({
                        'path': str(file_path),
                        'error': result.error_message or "未知错误"
                    })
                    self.log_message.emit(f"失败: {file_path.name}")
                    self.log_message.emit(f"  错误: {result.error_message}")

            self.finished.emit(results)

        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.files: List[Path] = []
        self.engine = RedactionEngine()
        self.worker = None

        # 输出目录设置
        self.output_dir: Optional[Path] = None
        self.save_in_original = True

        # 设置接受拖拽
        self.setAcceptDrops(True)

        self._init_ui()
        self._setup_connections()

        # 添加日志钩子，将日志输出到GUI
        self._setup_logger_hook()

    def _init_ui(self):
        """初始化UI"""
        self.setWindowTitle("法律脱敏工具 V1.3")
        self.setGeometry(100, 100, 950, 700)

        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # 标题
        title_label = QLabel("法律脱敏工具 V1.3")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)

        # 左侧面板
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)

        # 右侧面板
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)

        # 设置分割器比例
        splitter.setSizes([400, 500])

        # 版权信息标签
        copyright_label = QLabel("© 所有 huhaowen | 问题反馈: hu_haowen1@outlook.com")
        copyright_label.setStyleSheet("color: #888; font-size: 11px;")
        copyright_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(copyright_label)

        # 底部状态栏
        self.statusBar().showMessage("就绪 - 支持拖拽文件到窗口中")

    def _create_left_panel(self) -> QWidget:
        """创建左侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # 文件选择组
        file_group = QGroupBox("文件选择")
        file_layout = QVBoxLayout()

        # 拖拽提示
        drop_hint = QLabel("拖拽文件或文件夹到这里")
        drop_hint.setStyleSheet("""
            QLabel {
                background-color: #f0f8ff;
                border: 2px dashed #888;
                border-radius: 8px;
                padding: 15px;
                color: #555;
            }
        """)
        drop_hint.setAlignment(Qt.AlignCenter)
        file_layout.addWidget(drop_hint)

        # 按钮区域
        btn_layout = QHBoxLayout()
        self.add_file_btn = QPushButton("添加文件")
        self.add_file_btn.setMinimumHeight(35)
        btn_layout.addWidget(self.add_file_btn)

        self.add_folder_btn = QPushButton("添加文件夹")
        self.add_folder_btn.setMinimumHeight(35)
        btn_layout.addWidget(self.add_folder_btn)

        file_layout.addLayout(btn_layout)

        # 文件列表
        self.file_list = DraggableListWidget()
        self.file_list.files_dropped.connect(self._handle_dropped_files)
        file_layout.addWidget(self.file_list)

        # 文件数量标签
        self.file_count_label = QLabel("已选择 0 个文件")
        self.file_count_label.setStyleSheet("color: #666; font-size: 11px;")
        file_layout.addWidget(self.file_count_label)

        # 移除/清空按钮
        btn_layout2 = QHBoxLayout()
        self.remove_file_btn = QPushButton("移除选中文件")
        self.remove_file_btn.setMinimumHeight(30)
        btn_layout2.addWidget(self.remove_file_btn)

        self.clear_file_btn = QPushButton("清空列表")
        self.clear_file_btn.setMinimumHeight(30)
        btn_layout2.addWidget(self.clear_file_btn)

        file_layout.addLayout(btn_layout2)

        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # 输出位置组
        output_group = QGroupBox("保存位置")
        output_layout = QVBoxLayout()

        # 单选按钮组
        radio_layout = QHBoxLayout()
        self.output_radio_group = QButtonGroup()

        self.radio_original = QRadioButton("原文件夹")
        self.radio_original.setChecked(True)
        self.radio_original.toggled.connect(self._on_output_radio_changed)
        self.output_radio_group.addButton(self.radio_original)
        radio_layout.addWidget(self.radio_original)

        self.radio_custom = QRadioButton("自定义文件夹")
        self.radio_custom.toggled.connect(self._on_output_radio_changed)
        self.output_radio_group.addButton(self.radio_custom)
        radio_layout.addWidget(self.radio_custom)

        output_layout.addLayout(radio_layout)

        # 选择文件夹按钮和路径显示
        output_select_layout = QHBoxLayout()
        self.select_output_btn = QPushButton("选择文件夹")
        self.select_output_btn.setEnabled(False)
        self.select_output_btn.clicked.connect(self._select_output_dir)
        output_select_layout.addWidget(self.select_output_btn)

        self.output_path_label = QLabel("默认保存在原文件夹")
        self.output_path_label.setStyleSheet("color: #666; font-size: 11px;")
        output_select_layout.addWidget(self.output_path_label)

        output_layout.addLayout(output_select_layout)

        output_group.setLayout(output_layout)
        layout.addWidget(output_group)

        # 脱敏规则组
        rule_group = QGroupBox("脱敏规则")
        rule_layout = QVBoxLayout()

        self.rule_checkboxes = {}
        rule_labels = {
            'name': '主体姓名',
            'company': '公司名称',
            'case_number': '案号/案件编号',
            'id_card': '身份证号',
            'credit_code': '统一社会信用代码',
            'phone': '电话号码',
            'bank_card': '银行卡号',
            'address': '地址',
            'law_firm': '律师事务所名称',
        }

        for rule, label in rule_labels.items():
            checkbox = QCheckBox(label)
            if rule in DEFAULT_ENABLED_RULES:
                checkbox.setChecked(True)
            # 为律所名称添加提示
            if rule == 'law_firm':
                checkbox.setToolTip('投标制作时建议不勾选，以展示业绩')
            self.rule_checkboxes[rule] = checkbox
            rule_layout.addWidget(checkbox)

        rule_group.setLayout(rule_layout)
        layout.addWidget(rule_group)

        # 开始按钮
        self.start_btn = QPushButton("开始脱敏")
        self.start_btn.setMinimumHeight(45)
        start_font = QFont()
        start_font.setPointSize(14)
        start_font.setBold(True)
        self.start_btn.setFont(start_font)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a90d9;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
            QPushButton:pressed {
                background-color: #2968a8;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        layout.addWidget(self.start_btn)

        # 暂停和终止按钮
        control_layout = QHBoxLayout()

        self.pause_btn = QPushButton("暂停")
        self.pause_btn.setMinimumHeight(35)
        self.pause_btn.setEnabled(False)
        pause_font = QFont()
        pause_font.setPointSize(11)
        self.pause_btn.setFont(pause_font)
        self.pause_btn.setStyleSheet("""
            QPushButton {
                background-color: #ff9800;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f57c00;
            }
            QPushButton:pressed {
                background-color: #e65100;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        control_layout.addWidget(self.pause_btn)

        self.stop_btn = QPushButton("终止")
        self.stop_btn.setMinimumHeight(35)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setFont(pause_font)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:pressed {
                background-color: #b71c1c;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        control_layout.addWidget(self.stop_btn)

        layout.addLayout(control_layout)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        return panel

    def _create_right_panel(self) -> QWidget:
        """创建右侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # 日志标题
        log_label = QLabel("处理日志")
        log_font = QFont()
        log_font.setPointSize(12)
        log_font.setBold(True)
        log_label.setFont(log_font)
        layout.addWidget(log_label)

        # 日志文本框
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 10))
        layout.addWidget(self.log_text)

        # 清空日志按钮
        self.clear_log_btn = QPushButton("清空日志")
        self.clear_log_btn.setMaximumWidth(100)
        layout.addWidget(self.clear_log_btn, alignment=Qt.AlignRight)

        return panel

    def _setup_connections(self):
        """设置信号连接"""
        self.add_file_btn.clicked.connect(self._add_files)
        self.add_folder_btn.clicked.connect(self._add_folder)
        self.remove_file_btn.clicked.connect(self._remove_files)
        self.clear_file_btn.clicked.connect(self._clear_files)
        self.start_btn.clicked.connect(self._start_redaction)
        self.pause_btn.clicked.connect(self._pause_redaction)
        self.stop_btn.clicked.connect(self._stop_redaction)
        self.clear_log_btn.clicked.connect(self._clear_log)

    def _setup_logger_hook(self):
        """设置日志钩子，将logger输出显示在GUI中"""
        try:
            import sys
            from loguru import logger as loguru_logger

            # 定义日志处理函数
            def log_handler(message):
                record = message.record
                # 只显示INFO及以上级别的日志
                if record['level'].no >= 20:  # INFO = 20
                    formatted = f"[{record['level'].name}] {record['message']}"
                    self._add_log_to_gui(formatted)

            # 添加handler
            loguru_logger.add(log_handler, format="{message}")
        except Exception as e:
            # 静默失败，不影响程序运行
            pass

    def _add_log_to_gui(self, message: str):
        """添加日志到GUI（线程安全）"""
        from PyQt5.QtCore import QMetaObject, Qt, Q_ARG

        # 使用 invokeMethod 确保线程安全
        QMetaObject.invokeMethod(
            self.log_text,
            "append",
            Qt.QueuedConnection,
            Q_ARG(str, message)
        )

    def _on_output_radio_changed(self):
        """输出位置单选按钮变化"""
        self.save_in_original = self.radio_original.isChecked()
        self.select_output_btn.setEnabled(not self.save_in_original)

        if self.save_in_original:
            self.output_dir = None
            self.output_path_label.setText("默认保存在原文件夹")
        else:
            if self.output_dir:
                self.output_path_label.setText(f"保存到: {self.output_dir}")
            else:
                self.output_path_label.setText("请选择保存文件夹")

    def _select_output_dir(self):
        """选择输出目录"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "选择脱敏文件保存文件夹",
            ""
        )

        if folder_path:
            self.output_dir = Path(folder_path)
            self.output_path_label.setText(f"保存到: {self.output_dir}")

    # 拖拽事件处理
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            files.append(path)
        self._handle_dropped_files(files)
        event.acceptProposedAction()

    def _handle_dropped_files(self, file_paths: list):
        """处理拖拽的文件"""
        for path in file_paths:
            path_obj = Path(path)
            if path_obj.is_file():
                if path_obj.suffix.lower() in SUPPORTED_FORMATS:
                    if path_obj not in self.files:
                        self.files.append(path_obj)
                        self.file_list.addItem(path_obj.name)
            elif path_obj.is_dir():
                self._add_files_from_folder(path_obj)

        self._update_status()

    def _add_files_from_folder(self, folder: Path):
        """从文件夹添加文件"""
        added_count = 0
        for ext in SUPPORTED_FORMATS:
            for file_path in folder.rglob(f"*{ext}"):
                if file_path not in self.files:
                    self.files.append(file_path)
                    display_name = file_path.name
                    if len(self.files) > 1:
                        names = [f.name for f in self.files]
                        if names.count(file_path.name) > 1:
                            try:
                                display_name = f"{file_path.parent.name} / {file_path.name}"
                            except:
                                display_name = str(file_path)
                    self.file_list.addItem(display_name)
                    added_count += 1

        if added_count > 0:
            self._add_log(f"从文件夹添加了 {added_count} 个文件")

    def _add_files(self):
        """添加文件"""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择要脱敏的文件",
            "",
            "支持的文件 (*.docx *.pdf);;Word 文档 (*.docx);;PDF 文档 (*.pdf)"
        )

        for path in file_paths:
            file_path = Path(path)
            if file_path not in self.files:
                self.files.append(file_path)
                self.file_list.addItem(file_path.name)

        self._update_status()

    def _add_folder(self):
        """添加文件夹"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "选择包含要脱敏文件的文件夹",
            ""
        )

        if not folder_path:
            return

        folder = Path(folder_path)
        self._add_files_from_folder(folder)
        self._update_status()

    def _remove_files(self):
        """移除选中的文件"""
        current_row = self.file_list.currentRow()
        if current_row >= 0:
            self.file_list.takeItem(current_row)
            if current_row < len(self.files):
                self.files.pop(current_row)

        self._update_status()

    def _clear_files(self):
        """清空文件列表"""
        self.files.clear()
        self.file_list.clear()
        self._update_status()

    def _start_redaction(self):
        """开始脱敏处理"""
        if not self.files:
            QMessageBox.warning(self, "提示", "请先添加要处理的文件！")
            return

        # 检查输出目录
        if not self.save_in_original and not self.output_dir:
            QMessageBox.warning(self, "提示", "请选择保存文件夹！")
            return

        # 获取启用的规则
        enabled_rules = [
            rule for rule, checkbox in self.rule_checkboxes.items()
            if checkbox.isChecked()
        ]

        if not enabled_rules:
            QMessageBox.warning(self, "提示", "请至少选择一个脱敏规则！")
            return

        # 【扫描件预检测】本工具仅支持有文本层的 PDF
        pdf_files = [f for f in self.files if f.suffix.lower() == '.pdf']
        scanned_files = []
        if pdf_files:
            # 检测是否有扫描件
            for pdf_file in pdf_files:
                if PDFProcessor.is_scanned_pdf(pdf_file):
                    scanned_files.append(pdf_file.name)

            # 如果检测到扫描件，弹出错误提示并终止处理
            if scanned_files:
                file_list = '\n'.join(f'  • {f}' for f in scanned_files[:3])
                if len(scanned_files) > 3:
                    file_list += f'\n  • ...等 {len(scanned_files)} 个文件'

                QMessageBox.critical(
                    self,
                    "检测到扫描件",
                    f"检测到以下文件为扫描件/纯图片 PDF：\n\n{file_list}\n\n"
                    "本工具仅支持可搜索 PDF（有文本层的文档）。\n\n"
                    "请先使用 Adobe Acrobat Pro 或其他 OCR 软件将文件转换为可搜索 PDF，然后再导入本工具。"
                )
                self._add_log("检测到扫描件，终止处理")
                return

        # 清空日志并开始处理
        self.log_text.clear()
        self._add_log("=" * 50)
        self._add_log("开始脱敏处理...")
        self._add_log(f"启用的规则: {', '.join(enabled_rules)}")

        # 显示输出位置
        if self.save_in_original:
            self._add_log("保存位置: 原文件夹")
        else:
            self._add_log(f"保存位置: {self.output_dir}")

        self._add_log("=" * 50)

        # 禁用按钮
        self.start_btn.setEnabled(False)
        self.add_file_btn.setEnabled(False)
        self.add_folder_btn.setEnabled(False)
        # 启用暂停和终止按钮
        self.pause_btn.setEnabled(True)
        self.pause_btn.setText("暂停")
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # 启动工作线程
        self.worker = RedactionWorker(self.files, self.engine, enabled_rules, self.output_dir)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.log_message.connect(self._add_log)
        self.worker.paused.connect(self._on_worker_paused)
        self.worker.start()

    def _on_progress(self, value: int):
        """更新进度"""
        self.progress_bar.setValue(value)

    def _on_finished(self, results: dict):
        """处理完成"""
        self.start_btn.setEnabled(True)
        self.add_file_btn.setEnabled(True)
        self.add_folder_btn.setEnabled(True)
        # 禁用暂停和终止按钮
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("暂停")
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)

        success_count = len(results['success'])
        failed_count = len(results['failed'])
        total_matches = results['total_matches']
        was_stopped = results.get('stopped', False)

        self._add_log("=" * 50)
        if was_stopped:
            self._add_log("处理已终止！")
        else:
            self._add_log("处理完成！")
        self._add_log(f"成功: {success_count} 个文件")
        self._add_log(f"失败: {failed_count} 个文件")
        self._add_log(f"共处理: {total_matches} 个敏感信息")
        self._add_log("=" * 50)

        if results['success']:
            self._add_log("\n输出文件:")
            for path in results['success']:
                self._add_log(f"  - {path}")

        if results['failed']:
            self._add_log("\n失败的文件:")
            for item in results['failed']:
                if isinstance(item, dict):
                    self._add_log(f"  - {item['path']}")
                    self._add_log(f"    错误: {item['error']}")
                else:
                    # 兼容旧格式（字符串）
                    self._add_log(f"  - {item}")

        # 构建完成消息
        msg = f"处理完成！\n成功: {success_count} 个\n失败: {failed_count} 个\n共处理: {total_matches} 个敏感信息"

        QMessageBox.information(
            self,
            "完成",
            msg
        )

    def _on_error(self, error_msg: str):
        """处理错误"""
        self.start_btn.setEnabled(True)
        self.add_file_btn.setEnabled(True)
        self.add_folder_btn.setEnabled(True)
        # 禁用暂停和终止按钮
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("暂停")
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self._add_log(f"错误: {error_msg}")
        QMessageBox.critical(self, "错误", error_msg)

    def _on_worker_paused(self, is_paused: bool):
        """工作线程暂停状态变化"""
        if is_paused:
            self._add_log(">>> 处理已暂停 <<<")
        else:
            self._add_log(">>> 处理已恢复 <<<")

    def _pause_redaction(self):
        """暂停/恢复脱敏处理"""
        if self.worker and self.worker.isRunning():
            if self.worker._is_paused:
                # 当前是暂停状态，点击恢复
                self.worker.resume()
                self.pause_btn.setText("暂停")
            else:
                # 当前是运行状态，点击暂停
                self.worker.pause()
                self.pause_btn.setText("继续")

    def _stop_redaction(self):
        """终止脱敏处理"""
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(
                self,
                "确认终止",
                "确定要终止当前处理吗？\n\n已处理的文件将保留，未完成的文件将被跳过。",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.worker.stop()

    def _add_log(self, message: str):
        """添加日志"""
        self.log_text.append(message)

    def _clear_log(self):
        """清空日志"""
        self.log_text.clear()

    def _update_status(self):
        """更新状态栏"""
        count = len(self.files)
        self.file_count_label.setText(f"已选择 {count} 个文件")
        if self.files:
            self.statusBar().showMessage(f"已选择 {count} 个文件")
        else:
            self.statusBar().showMessage("就绪 - 支持拖拽文件到窗口中")


def main():
    """主函数"""
    # 设置高DPI支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


__all__ = ['MainWindow', 'main']
