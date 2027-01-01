import os
import sys
from functools import partial
from pathlib import Path

from PySide6 import QtWidgets, QtGui, QtCore

from bg4_tool.classes import BinGluArchive, BinGluError, BinGluModes, BG4Archive
from bg4_tool.constants import *


def main():
    # with open("BPCML_version4.dat", "rb") as test_in, open("export_lin.dat", "wb") as test_out:
    #     test = BG4Archive.extract_file_data_by_name("_CA_INFO_", test_in.read())
    #     test_out.write(test)

    # with open("BAI_version5.dat", "rb") as test_in, open("export_bin.dat", "wb") as test_out:
    #     test = BG4Archive.extract_file_data_by_name("atk_pc_sp_ml_meteo.bai", test_in.read())
    #     test_out.write(test)

    # with open("BAI_version5_collision.dat", "rb") as test_in, open("export_hsh.dat", "wb") as test_out:
    #     test = BG4Archive.extract_file_data_by_name("atk_pc_solo_jump.bai", test_in.read())
    #     test_out.write(test)

    # from bg4_tool.script import decompress_blz
    # with open("BCol.dat", "rb") as test_in, open("BCol_out.dat", "wb") as test_out:
    #     test = decompress_blz(test_in.read())
    #     test_out.write(test)

    app = QtWidgets.QApplication(sys.argv)

    if os.name == 'nt':
        app.setStyle('Fusion')

    window = MainWindow(app)
    window.adjustSize()

    screen_center = QtWidgets.QApplication.primaryScreen().availableGeometry().center()
    window_geometry = window.frameGeometry()
    window_geometry.moveCenter(screen_center)
    window.move(window_geometry.topLeft())

    window.show()

    sys.exit(app.exec())

if __name__ == '__main__':
    main()


# TODO: all placeholder text
# TODO: let the user restore names to files that only have a hash or index
# TODO: let the user change details per file, like compression and name and shit
# TODO: let the user force all files be reset to the default compression method defined at the top
# TODO: be able to drag and drop files to reorganize and move between folders
# TODO: be able to drop archives onto the window to import them
# TODO: check all files during import for whether there are nested archive files
#       DO NOT ALLOW THE USER TO SWAP A FOLDER FOR AN ARCHIVE IN THE PROGRAM, only deal with that semantic difference when saving and/or loading an archive from a folder on the user's pc
#       don't bother checking for a data component for a two-file header, just display it as a nested folder
#       if data component isn't found, disallow any data-related changing for nested files, inform the user that they need to save the parent archive first (at which point it'll ask the user to identify the data chunk during saving)
#       if data is changed in any nested files, extract and import the archive file as a new object, change the file data in it, and export it back into the parent archive's data
#       file ID number should be identical to its parent in the same column, and make a new column for sub-numbers within the archive
class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, parent):
        super(MainWindow, self).__init__()

        self.current_binglu_data = None
        self.current_save_path = None

        self.current_binglu_name = ""
        self.current_binglu_saved = True

        self._update_window_title()

        menu_bar = self.menuBar()
        self.menu_bar_file = menu_bar.addMenu("file")

        self.menu_bar_file_new = QtGui.QAction("new", self)
        self.menu_bar_file_new.setShortcut(QtGui.QKeySequence.StandardKey.New)
        self.menu_bar_file_new.triggered.connect(self.new_file)
        self.menu_bar_file.addAction(self.menu_bar_file_new)

        self.menu_bar_file_open = QtGui.QAction("open", self) # TODO
        self.menu_bar_file_open.setShortcut(QtGui.QKeySequence.StandardKey.Open)
        # self.menu_bar_file_open.triggered.connect(self.new_file)
        self.menu_bar_file.addAction(self.menu_bar_file_open)

        self.menu_bar_file_save = QtGui.QAction("save", self)
        self.menu_bar_file_save.setShortcut(QtGui.QKeySequence.StandardKey.Save)
        self.menu_bar_file_save.triggered.connect(self.save_file)
        self.menu_bar_file.addAction(self.menu_bar_file_save)

        self.menu_bar_file_save_as = QtGui.QAction("save as", self)
        self.menu_bar_file_save_as.setShortcut(QtGui.QKeySequence.StandardKey.SaveAs)
        self.menu_bar_file_save_as.triggered.connect(partial(self.save_file, True))
        self.menu_bar_file.addAction(self.menu_bar_file_save_as)

        self.menu_bar_file.addSeparator() # -----------------------------------------

        self.menu_bar_file_import = QtGui.QAction("import", self)
        # self.menu_bar_file_import.setShortcut(QtGui.QKeySequence.StandardKey.Open)
        self.menu_bar_file_import.triggered.connect(self.import_archive_file)
        self.menu_bar_file.addAction(self.menu_bar_file_import)

        self.menu_bar_file_export = QtGui.QAction("export", self)
        # self.menu_bar_file_export.setShortcut(QtGui.QKeySequence.StandardKey.Save)
        self.menu_bar_file_export.triggered.connect(self.export_archive_file)
        self.menu_bar_file.addAction(self.menu_bar_file_export)

        self.menu_bar_file.addSeparator() # -----------------------------------------

        self.menu_bar_file_quit = QtGui.QAction("quit", self) # TODO: make it check whether you've saved
        self.menu_bar_file_quit.setShortcut(QtGui.QKeySequence.StandardKey.Quit)
        self.menu_bar_file_quit.triggered.connect(QtWidgets.QApplication.quit)
        self.menu_bar_file.addAction(self.menu_bar_file_quit)

        main = QtWidgets.QWidget()
        main_layout = QtWidgets.QGridLayout(main)
        self.setCentralWidget(main)

        self.mode_selector_text = QtWidgets.QLabel()
        self.mode_selector = QtWidgets.QComboBox()
        self.mode_selector_text.setBuddy(self.mode_selector)
        self.mode_selector.addItems([str(i) for i in BinGluArchive.implemented_modes])
        self.mode_selector.currentIndexChanged.connect(self.set_mode)
        main_layout.addWidget(self.mode_selector_text, 0, 0)
        main_layout.addWidget(self.mode_selector, 1, 0)

        checkboxes = QtWidgets.QWidget()
        checkboxes_layout = QtWidgets.QVBoxLayout(checkboxes)
        checkboxes_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(checkboxes, 6, 0)

        toggles = [
            BinGluArchive.single_file_keyword,
            BinGluArchive.use_index_keyword,
            BinGluArchive.pad_archive_keyword,
        ]

        self.toggle_checkboxes = {}
        self.fake_checkboxes = {}
        for toggle in toggles:
            checkbox = QtWidgets.QCheckBox()
            checkboxes_layout.addWidget(checkbox)

            checkbox.clicked.connect(partial(self.toggle_property, toggle))

            self.toggle_checkboxes[toggle] = checkbox

            fakebox = QtWidgets.QCheckBox()
            fakebox.setEnabled(False)
            index = checkboxes_layout.indexOf(checkbox)
            checkboxes_layout.insertWidget(index, fakebox)

            self.fake_checkboxes[toggle] = fakebox

        self.compression_selector_text = QtWidgets.QLabel()
        self.compression_selector = QtWidgets.QComboBox()
        self.compression_selector_text.setBuddy(self.compression_selector)
        self.compression_selector.addItems([str(i) for i in BinGluArchive.implemented_compression_methods])
        self.compression_selector.currentIndexChanged.connect(self.set_compression)
        main_layout.addWidget(self.compression_selector_text, 2, 0)
        main_layout.addWidget(self.compression_selector, 3, 0)

        self.replaceable_stack = QtWidgets.QStackedWidget()
        self.replaceable_stack.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)
        self.replaceable_stack_text = QtWidgets.QStackedWidget()
        self.replaceable_stack_text.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)
        main_layout.addWidget(self.replaceable_stack_text, 4, 0)
        main_layout.addWidget(self.replaceable_stack, 5, 0)

        self.bucket_solution_selector_text = QtWidgets.QLabel()
        self.bucket_solution_selector = QtWidgets.QComboBox()
        self.bucket_solution_selector_text.setBuddy(self.bucket_solution_selector)
        self.bucket_solution_selector.addItems([str(i) for i in range(3)])
        self.bucket_solution_selector.currentIndexChanged.connect(self.set_bucket_solution)
        self.replaceable_stack_text.addWidget(self.bucket_solution_selector_text)
        self.replaceable_stack.addWidget(self.bucket_solution_selector)

        self.base_index_selector_text = QtWidgets.QLabel()
        self.base_index_selector = QtWidgets.QSpinBox()
        self.base_index_selector_text.setBuddy(self.base_index_selector)
        self.base_index_selector.setRange(0, 0x7FFFFFFF)
        self.base_index_selector.setSingleStep(0x1000)
        self.base_index_selector.setDisplayIntegerBase(16)
        self.base_index_selector.setPrefix("0x")
        self.base_index_selector.valueChanged.connect(self.set_base_index)
        self.replaceable_stack_text.addWidget(self.base_index_selector_text)
        self.replaceable_stack.addWidget(self.base_index_selector)

        self.padding_type_selector_text = QtWidgets.QLabel()
        self.padding_type_selector = QtWidgets.QComboBox()
        self.padding_type_selector_text.setBuddy(self.padding_type_selector)
        self.padding_type_selector.addItems([str(i) for i in range(2)])
        self.padding_type_selector.currentIndexChanged.connect(self.set_padding_type)
        self.replaceable_stack_text.addWidget(self.padding_type_selector_text)
        self.replaceable_stack.addWidget(self.padding_type_selector)

        self.fake_padding_type_selector_text = QtWidgets.QLabel()
        self.fake_padding_type_selector_text.setEnabled(False)
        self.fake_padding_type_selector = QtWidgets.QComboBox()
        self.fake_padding_type_selector.setEnabled(False)
        self.fake_padding_type_selector_text.setBuddy(self.fake_padding_type_selector)
        self.fake_padding_type_selector.addItems([str(i) for i in range(2)])
        self.fake_padding_type_selector.setCurrentIndex(1)
        self.replaceable_stack_text.addWidget(self.fake_padding_type_selector_text)
        self.replaceable_stack.addWidget(self.fake_padding_type_selector)

        self.file_tree = QtWidgets.QTreeWidget()
        self.file_tree.setColumnCount(2)
        self.file_tree.hideColumn(1)
        self.file_tree.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self.tree_context_menu)
        self.file_tree.setItemDelegate(IndexedItemDelegate(self.file_tree))
        main_layout.addWidget(self.file_tree, 7, 0)

        self._set_program_icons()
        self._set_program_text()
        self.initialize_tree_view()
        self.new_file()

    def _set_program_text(self):
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file.setTitle(self.tr("&File"))
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_new.setText(self.tr("&New"))
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_open.setText(self.tr("&Open") + " (NYI)")
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_save.setText(self.tr("&Save") + " (WIP)")
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_save_as.setText(self.tr("Save &as") + " (WIP)")
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_import.setText(self.tr("&Import"))
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_export.setText(self.tr("&Export"))
        #: The "&" symbol will underline a letter and cause the option to be selectable by pressing the letter on your keyboard while holding Alt. Please ensure all letters that are given this property within each submenu and in the toolbar itself are unique, so all options can be selected this way.
        self.menu_bar_file_quit.setText(self.tr("&Quit"))

        self.mode_selector_text.setText(self.tr("Archive Mode:"))

        modes = {
            BinGluModes.SIMPLE_INDEX: [
                self.tr("Simple Index Table ({0})").format("BG"),
                "this is a placeholder",
            ],
            BinGluModes.PREFIXED_INDEX: [
                self.tr("Prefixed Index Table ({0})").format("BG2"),
                "this is a placeholder",
            ],
            BinGluModes.COMPLEX_INDEX: [
                self.tr("Complex Index Table ({0})").format("BG3"),
                "this is a placeholder",
            ],
            BinGluModes.BINARY_SEARCH: [
                self.tr("Compact Binary Search ({0})").format("BG4"),
                self.tr("Uses binary searching to quickly sort through every file's name hash. Does not store file names, and fails to export if two file names share a hash."),
            ],
            BinGluModes.SAFE_BUCKET_SEARCH: [
                self.tr("Quick Name Lookup ({0})").format("BG4"),
                self.tr("Uses search buckets to narrow down the file being searched for extremely quickly. Stores file names in case two names share a hash."),
            ],
            BinGluModes.SAFE_BINARY_SEARCH: [
                self.tr("Safe Binary Search ({0})").format("BG4"),
                self.tr("Uses binary searching to sort through every file's name hash. Stores file names in case two names share a hash."),
            ],
        }

        for i, mode in enumerate(BinGluArchive.implemented_modes):
            name_string, desc_string = modes[mode]
            self.mode_selector.setItemText(i, self.tr("Mode {0}: {1}").format(mode.value, name_string))
            self.mode_selector.setItemData(i, desc_string, QtCore.Qt.ItemDataRole.ToolTipRole)

        pad_archive_amount = self.current_binglu_data.pad_archive_amount if self.current_binglu_data is not None else 128

        toggles = {
            BinGluArchive.single_file_keyword: [
                self.tr("Export Single File"),
                self.tr("Disabling this will split the archive into a '_Header' file and a '_Data' file. Lowers RAM overhead for extremely large archives."),
            ],
            BinGluArchive.use_index_keyword: [
                self.tr("Use File Index"),
                self.tr("Creates a table that tracks the index of each file in the archive. Necessary for archives that can use an index to find a file."),
            ],
            BinGluArchive.pad_archive_keyword: [
                self.tr("Pad Archive to {0} Bytes").format(pad_archive_amount),
                self.tr("Can help enforce byte alignment if the context for the archive requires it."),
            ],
        }

        for key, checkbox in self.toggle_checkboxes.items():
            name_string, desc_string = toggles.get(key, ["", ""])
            checkbox.setText(name_string)
            checkbox.setToolTip(desc_string)

        for key, checkbox in self.fake_checkboxes.items():
            name_string, desc_string = toggles.get(key, ["", ""])
            checkbox.setText(name_string)
            checkbox.setToolTip(desc_string)

        self.compression_selector_text.setText(self.tr("Default Compression Method:"))

        compressions = {
            None: [
                self.tr("Uncompressed"),
                self.tr("Creates a large archive, but is quick to import and export for rapid changes."),
            ],
            'f0': [
                self.tr("Forward: LZ10"),
                self.tr("Standard LZSS-like compression, slower to decompress than Backward. Faster to compress but slightly larger than LZ11."),
            ],
            'f1': [
                self.tr("Forward: LZ11"),
                self.tr("Standard LZSS-like compression, slower to decompress than Backward. Slower to compress but slightly smaller than LZ10."),
            ],
            'b0': [
                self.tr("Backward: AlphaDream"),
                self.tr("In-place LZSS-like compression, faster to decompress than Forward. Produces files that are byte-matching with the original archives."),
            ],
            'b1': [
                self.tr("Backward: Nintendo"),
                self.tr("In-place LZSS-like compression, faster to decompress than Forward. Produces files that match Nintendo's official algorithm."),
            ],
            'b2': [
                self.tr("Backward: CUE"),
                self.tr("In-place LZSS-like compression, faster to decompress than Forward. Slow to compress, but produces files much smaller than official algorithms."),
            ],
            'r': [
                "this is a placeholder",
                "this is a placeholder",
            ],
        }

        for i, compression in enumerate(BinGluArchive.implemented_compression_methods):
            name_string, desc_string = compressions[compression]
            self.compression_selector.setItemText(i, name_string)
            self.compression_selector.setItemData(i, desc_string, QtCore.Qt.ItemDataRole.ToolTipRole)

        self.bucket_solution_selector_text.setText("Search Bucket Solution:")

        bucket_solution_methods = [
            [
                "Smallest Buckets",
                "Finds the smallest search buckets that are valid, resulting in lightning fast file search times and lots of wasted file space.",
            ], [
                "Second Smallest Buckets",
                "Finds the smallest valid bucket size and uses the next size up, resulting in relatively fast file search times and some wasted file space.",
            ], [
                "Most Space Efficient",
                "Compares bucket sizes until an increase in file space is found, resulting in relatively slow file search times but very little wasted file space.",
            ],
        ]

        for i, method in enumerate(bucket_solution_methods):
            name_string, desc_string = method
            self.bucket_solution_selector.setItemText(i, name_string)
            self.bucket_solution_selector.setItemData(i, desc_string, QtCore.Qt.ItemDataRole.ToolTipRole)

        self.base_index_selector_text.setText(self.tr("Base Index"))
        self.base_index_selector.setToolTip(self.tr("The base value that gets subtracted from the index when looking up a file in the archive. Essentially, where the archive is 'mounted.'"))

        self.padding_type_selector_text.setText(self.tr("Archive Padding Type"))
        self.fake_padding_type_selector_text.setText(self.tr("Archive Padding Type"))

        padding_types = [
            [
                self.tr("0x00 Bytes"),
                self.tr("This option effectively makes no difference, its only purpose is for byte-matching existing archives."),
            ], [
                self.tr("0xFF Bytes"),
                self.tr("This option effectively makes no difference, its only purpose is for byte-matching existing archives."),
            ],
        ]

        for i, padding_type in enumerate(padding_types):
            name_string, desc_string = padding_type
            self.padding_type_selector.setItemText(i, name_string)
            self.padding_type_selector.setItemData(i, desc_string, QtCore.Qt.ItemDataRole.ToolTipRole)
            self.fake_padding_type_selector.setItemText(i, name_string)
            self.fake_padding_type_selector.setItemData(i, desc_string, QtCore.Qt.ItemDataRole.ToolTipRole)
        
        self.file_tree.setHeaderLabels([self.tr("File Tree")])

    def _set_program_icons(self):
        icon_path = "img_icons"
        self.icons = {
            "main":   self._grab_icon(icon_path, 1, (16, 16)),
            "folder": self._grab_icon(icon_path, 2, (16, 16)),
        }

        ov_icon = self._grab_icon(icon_path, 4, (16, 16))
        for string, index in [("file", 3), ("comp_b0", 5), ("comp_b1", 6), ("comp_b2", 7), ("comp_r",  8), ("comp_f0", 9), ("comp_f1", 10)]:
            icon = self._grab_icon(icon_path, index, (16, 16))
            self.icons[f"{string}"] = icon

            icon = self._icon_mask(base_icon = icon, overlay_icon = ov_icon, alpha = 0.3)
            self.icons[f"ov_{string}"] = icon

    def _throw_error(self, error_code, error_message, file_indices):
        verbose_message = { # super easy errors are given a translatable "extra info" blurb.
            #100: "Import Error: Unknown",
             101: self.tr("This file's header is not valid. It may be compressed, corrupted, or not an archive at all."),
            #102: "Import Error: Data File Not Provided",
            #103: "The header uses file indexing, but the table is corrupted",

            #200: "Export Error: Unknown",
            #201: "Export Error: Buckets Too Small",
             202: self.tr("Multiple files' names yielded the same hash, which cannot be handled with the current export settings."),
             203: self.tr("Archive is too large to export."),
             204: self.tr("File within archive is too large to export."),
             205: self.tr("At least one file lacks a name, which cannot be handled with the current export settings."),
             206: self.tr("At least one file lacks a name, which cannot be handled with the current export settings."),

            #300: "Access Error: Unknown",
            #301: "Access Error: Bad Property",
            #302: "Access Error: Bad File Name",
            #303: "Access Error: File Does Not Exist",
            #304: "Access Error: Unsupported Mode",
            #305: "Access Error: Indexed Access Not Supported",
            #306: "Access Error: Unsupported Compression Method",
             307: self.tr("A file attempted to read out-of-bounds data from the data section. Are you sure the correct data section was selected?"),
            #308: "Access Error: Hashed Access Not Supported",
        }.get(error_code)

        #: Formatted as "Error 101 - Import Error: Bad Header" for example
        error_string_0 = self.tr("An error has occured!\nError {0} - {1}").format(error_code, error_message)
        #: Appended directly to the first error string if a special blurb is provided for the current error
        error_string_1 = self.tr("\n\nAdditional info about this error:\n{0}").format(verbose_message) if verbose_message is not None else ""
        #: Appended directly to the first and second error string if file indices were provided for the error
        error_string_2 = self.tr("\n\nThe following file ID(s) raised this error:\n{0}").format(QtCore.QLocale().createSeparatedList([str(number) for number in file_indices])) if len(file_indices) > 0 else ""

        QtWidgets.QMessageBox.warning(
            self,
            #: Window Title.
            self.tr("An Error Has Occurred"),
            error_string_0 + error_string_1 + error_string_2,
        )



    def new_file(self):
        self.current_binglu_data = BinGluArchive.new_archive()
        #: Name for a newly created archive.
        self._update_name(self.tr("Untitled"))
        self._update_saved(True)
        self.rebuild_tree_view()

    def save_file(self, force_try = False):
        # TODO: do header yamls
        if (self.current_save_path is None) or force_try:
            folder = self._general_select_folder(Path(self.current_binglu_name))
            if folder is None:
                return
        else:
            folder = self.current_save_path

        folder_path = Path(folder)

        # gather all saved file names
        archive_file_names = self._gather_archive_file_names(self.current_binglu_data)

        # ensure the directory is empty (not including ignored files), as long as it is not already either identical to the current archive, or already being worked on
        for file in folder_path.rglob("*"):
            relative_string = str(file.relative_to(folder_path))
            file_is_ignored = relative_string[0] == "."
            if self.current_save_path != folder_path and file.is_file() and not file_is_ignored and not relative_string in archive_file_names:
                QtWidgets.QMessageBox.warning(
                    self,
                    #: Window Title.
                    self.tr("Directory Not Empty"),
                    self.tr("Please choose an empty directory to save project to."),
                )
                return

        # write individual files
        for i, file in enumerate(archive_file_names):
            file_data = self.current_binglu_data.get_uncompressed_file_contents(i, is_by_index = True)
            with open(folder_path / file, "wb") as file_path:
                file_path.write(file_data)

        self.current_save_path = folder_path
        self._update_name(folder_path.stem)
        self._update_saved(True)
        self.rebuild_tree_view()

    def _gather_archive_file_names(self, archive):
        archive_file_names = []
        for i, file in enumerate(archive.files):
            if file["file_name"] is not None:
                archive_file_names.append(file["file_name"])
            elif file["name_hash"] is not None:
                archive_file_names.append(f"(hash;{file["name_hash"]:08X})")
            else:
                archive_file_names.append(f"(index;{i:04X})")
        return archive_file_names



    def _update_name(self, name):
        self.current_binglu_name = name
        self._update_window_title()

    # TODO: keep track of what was actually changed so the whole thing doesn't need to be saved every time (that includes file order changes for (index) files, and name updates for (hash) files)
    def _update_saved(self, saved):
        self.current_binglu_saved = saved
        self._update_window_title()

    def _update_window_title(self):
        name = self.current_binglu_name
        if not self.current_binglu_saved:
            name += "*"
        self.setWindowTitle(name)

    def set_mode(self, mode_index):
        set_property = BinGluArchive.mode_keyword
        mode = BinGluArchive.implemented_modes[mode_index]
        self.current_binglu_data.set_property(set_property, mode)
        self._update_saved(False)
        self.rebuild_tree_view()

    def toggle_property(self, set_property):
        checked = self.toggle_checkboxes[set_property].isChecked()
        self.current_binglu_data.set_property(set_property, checked)
        self._update_saved(False)

    def set_compression(self, compression_index):
        set_property = BinGluArchive.compression_method_keyword
        compression = BinGluArchive.implemented_compression_methods[compression_index]
        self.current_binglu_data.set_property(set_property, compression)
        self._update_saved(False)
        self.rebuild_tree_view()

    def set_bucket_solution(self, bucket_solution_mode):
        set_property = BinGluArchive.bucket_solution_keyword
        self.current_binglu_data.set_property(set_property, bucket_solution_mode)
        self._update_saved(False)

    def set_base_index(self, base_index):
        set_property = BinGluArchive.base_index_keyword
        self.current_binglu_data.set_property(set_property, base_index)
        self._update_saved(False)

    def set_padding_type(self, padding_type):
        set_property = BinGluArchive.padding_type_keyword
        self.current_binglu_data.set_property(set_property, padding_type)
        self._update_saved(False)

    def import_archive_file(self):
        QtWidgets.QMessageBox.about(
            self,
            #: Window Title.
            self.tr("Select an Archive"),
            self.tr("Please select an archive to import."),
        )

        primary_file, path = self._general_import_file()
        if primary_file is None:
            return

        output = self._import_archive_file(primary_file, path)
        if output is None:
            return

        self.current_binglu_data, name = output
        self._update_name(name)

        self.current_save_path = None
        self._update_saved(False)
        self.initialize_tree_view()
        self.rebuild_tree_view()

    def _import_archive_file(self, primary_file, path):
        archive_data = None
        try:
            try:
                archive_data = BinGluArchive.import_archive_general(primary_file)
                archive_name = path.stem
            except BinGluError as e:
                if e.error_code != 102:
                    raise e

                QtWidgets.QMessageBox.about(
                    self,
                    #: Window Title.
                    self.tr("Data File Needed"),
                    self.tr("Please select the Data section file for archive '{0}'.").format(path.stem),
                )

                secondary_file, second_path = self._general_import_file(path.parent)
                if secondary_file is None:
                    return

                archive_data = BinGluArchive.import_archive_general(primary_file, secondary_file)
                common_name = os.path.commonprefix([str(path.stem), str(second_path.stem)])
                archive_name = common_name.removesuffix("_")
                if not archive_name:
                    archive_name = str(second_path.stem)
        except BinGluError as e:
            self._throw_error(e.error_code, str(e), e.file_indices)
            return None
        else:
            return archive_data, archive_name

    def export_archive_file(self):
        path = Path("").resolve()

        key = BinGluArchive.mode_keyword
        mode = self.current_binglu_data.get_property(key)
        warning = None
        match mode:
            case BinGluModes.BINARY_SEARCH:
                warning = self.tr("You are using Mode 3 to export this archive. This is supported, but not recommended.\n\nSince file names are lost when exporting this way, you or other people will not be able to see file names when importing the archive.\n\nUsing Mode 3 also means other programs may not be able to open this archive properly.")

        if warning is not None:
            QtWidgets.QMessageBox.warning(
                self,
                #: Window Title.
                self.tr("Export Settings Not Recommended"),
                warning,
            )

        key = BinGluArchive.single_file_keyword
        if self.current_binglu_data.get_property(key):
            path_0, _ = QtWidgets.QFileDialog.getSaveFileName(
                self,
                #: Window Title.
                self.tr("Export File"),
                f"{path}/{self.current_binglu_name}.dat",
            )

            if path_0 == '':
                return

            path_1 = None
        else:
            path_0, _ = QtWidgets.QFileDialog.getSaveFileName(
                self,
                #: Window Title.
                self.tr("Export File Header Section"),
                f"{path}/{self.current_binglu_name}_Header.dat",
            )

            if path_0 == '':
                return

            path_1, _ = QtWidgets.QFileDialog.getSaveFileName(
                self,
                #: Window Title.
                self.tr("Export File Data Section"),
                f"{path}/{self.current_binglu_name}_Data.dat",
            )

            if path_1 == '':
                return

        try:
            main_file, sub_file = self.current_binglu_data.export_archive()
        except BinGluError as e:
            self._throw_error(e.error_code, str(e), e.file_indices)
        else:
            with open(path_0, "wb") as file:
                file.write(main_file)
            if path_1 is not None:
                with open(path_1, "wb") as file:
                    file.write(sub_file)

            QtWidgets.QMessageBox.about(
                self,
                #: Window Title.
                self.tr("Export Successful"),
                self.tr("{0} has been successfully exported!").format(self.current_binglu_name),
            )



    def tree_context_menu(self, pos):
        menu = QtWidgets.QMenu(self)

        file = self.file_tree.itemAt(pos)
        if not file:
            item_name = ""
            item_id = None
            item_type = "top"
        else:
            item_name = file.full_item_name
            item_id = file.file_id
            item_type = file.item_type

        if item_type == "file": self.file_context_menu(item_name, item_id, menu)

        menu.exec(QtGui.QCursor.pos())

    def file_context_menu(self, item_name, item_id, menu):
        def replace_file():
            data, _ = self._general_import_file()
            if data is None:
                return
            self.current_binglu_data.set_file_data(item_id, data, is_by_index = True)
            self._update_saved(True)

        def extract_file(item_name, item_id):
            data = self.current_binglu_data.get_uncompressed_file_contents(item_id, is_by_index = True)
            self._general_export_file(item_name, data)

        action_replace_file = QtGui.QAction(self.tr("Replace File Contents"), self)
        action_replace_file.triggered.connect(replace_file)
        menu.addAction(action_replace_file)

        if self.current_binglu_data.get_file_is_compressed(item_id, is_by_index = True):
            string = self.tr("Decompress and Extract")
        else:
            string = self.tr("Extract File Contents")

        action_extract_file = QtGui.QAction(string, self)
        action_extract_file.triggered.connect(partial(extract_file, item_name, item_id))
        menu.addAction(action_extract_file)



    def initialize_tree_view(self):
        self.file_tree.clear()

        top_parent = NumericTreeItem(self.file_tree)
        top_parent.full_item_name = ""
        top_parent.item_type = "top"
        top_parent.file_id = None

    def rebuild_tree_view(self): # TODO: change the availability of compression mode depending on the current mode
        key = BinGluArchive.mode_keyword
        mode = self.current_binglu_data.get_property(key)
        mode_index = BinGluArchive.implemented_modes.index(mode)
        self.mode_selector.blockSignals(True)
        self.mode_selector.setCurrentIndex(mode_index)
        self.mode_selector.blockSignals(False)

        getter_methods = {
            BinGluArchive.single_file_keyword: self.current_binglu_data.archive_uses_single_file,
            BinGluArchive.use_index_keyword: self.current_binglu_data.archive_uses_index_table,
            BinGluArchive.pad_archive_keyword: lambda x: False,
        }

        for key, checkbox in self.toggle_checkboxes.items():
            if key in self.current_binglu_data.supported_properties:
                toggle_state = self.current_binglu_data.get_property(key)
                checkbox.setChecked(toggle_state)
                checkbox.setHidden(False)
                self.fake_checkboxes[key].setHidden(True)
            else:
                toggle_state = getter_methods[key]()
                self.fake_checkboxes[key].setChecked(toggle_state)
                checkbox.setHidden(True)
                self.fake_checkboxes[key].setHidden(False)

        key = BinGluArchive.compression_method_keyword
        compression = self.current_binglu_data.get_property(key)
        compression_index = BinGluArchive.implemented_compression_methods.index(compression)
        self.compression_selector.blockSignals(True)
        self.compression_selector.setCurrentIndex(compression_index)
        self.compression_selector.blockSignals(False)

        uses_buckets = mode == BinGluModes.SAFE_BUCKET_SEARCH
        self.bucket_solution_selector_text.setEnabled(uses_buckets)
        self.bucket_solution_selector.setEnabled(uses_buckets)

        key = BinGluArchive.bucket_solution_keyword
        bucket_solution = self.current_binglu_data.get_property(key)
        self.bucket_solution_selector.blockSignals(True)
        self.bucket_solution_selector.setCurrentIndex(compression_index)
        self.bucket_solution_selector.blockSignals(False)

        replaceable_widgets = [
            [BinGluArchive.bucket_solution_keyword, self.bucket_solution_selector, self.bucket_solution_selector_text, self.bucket_solution_selector.setCurrentIndex],
            [BinGluArchive.base_index_keyword, self.base_index_selector, self.base_index_selector_text, self.base_index_selector.setValue],
            [BinGluArchive.padding_type_keyword, self.padding_type_selector, self.padding_type_selector_text, self.padding_type_selector.setCurrentIndex],
        ]

        all_failed = True
        for i, (key, widget, widget_text, property_setter) in enumerate(replaceable_widgets):
            prop = self.current_binglu_data.get_property(key)
            widget.blockSignals(True)
            property_setter(prop)
            widget.blockSignals(False)

            if key in self.current_binglu_data.supported_properties:
                all_failed = False
                self.replaceable_stack_text.setCurrentIndex(i)
                self.replaceable_stack.setCurrentIndex(i)

        if all_failed:
            self.replaceable_stack_text.setCurrentIndex(i + 1)
            self.replaceable_stack.setCurrentIndex(i + 1)

        key = BinGluArchive.pad_archive_keyword
        self.toggle_checkboxes[key].setText(self.tr("Pad Archive to {0} Bytes").format(self.current_binglu_data.pad_archive_amount))
        self.fake_checkboxes[key].setText(self.tr("Pad Archive to {0} Bytes").format(self.current_binglu_data.pad_archive_amount))

        top_parent = self.file_tree.topLevelItem(0)
        files = self.current_binglu_data.files.copy()
        for i, file_data in enumerate(files):
            file = file_data["name_hash"] if file_data["file_name"] is None else file_data["file_name"]
            directory = file.split('/') if isinstance(file, str) else [str(file)]

            current_parent = top_parent
            target_file_id = len(directory) - 1
            full_directory_name = ""
            for j, folder in enumerate(directory):
                has_folder_already = False

                if full_directory_name != "":
                    full_directory_name += "/"
                full_directory_name += folder

                for k in range(current_parent.childCount()):
                    child = current_parent.child(k)
                    if child.full_item_name == full_directory_name:
                        has_folder_already = True
                        current_parent = child
                        break

                if not has_folder_already:
                    current_parent = NumericTreeItem(current_parent)
                    current_parent.full_item_name = full_directory_name if isinstance(file, str) else file
                    current_parent.item_type = "file" if j == target_file_id else "folder"
                    current_parent.needs_to_be_deleted = False
                    current_parent.file_id = i

        self.update_tree_view()

    def update_tree_view(self):
        iterator = QtWidgets.QTreeWidgetItemIterator(self.file_tree)
        selected_item = None
        while iterator.value():
            item = iterator.value()

            name = item.full_item_name
            content = [name.split('/')[-1]] if isinstance(name, str) else [str(name)]
            if name == "":
                content[0] = self.current_binglu_name
            if name is None:
                content[0] = ""

            if item.item_type == "file":
                content.append(str(item.file_id))

            self.file_tree.blockSignals(True)
            [item.setText(i, text) for i, text in enumerate(content)]

            match item.item_type:
                case "folder":
                    item.setIcon(0, self.icons["folder"])
                case "file":
                    comp_type = self.current_binglu_data.get_file_compression_type(item.file_id, is_by_index = True, exact_value = True)
                    icon_string = "ov_" if comp_type != 'm' else ""

                    if comp_type == 'm':
                        comp_type = self.current_binglu_data.get_file_compression_type(item.file_id, is_by_index = True)

                    if comp_type is None:
                        icon_string += "file"
                    else:
                        icon_string += f"comp_{comp_type}"

                    item.setIcon(0, self.icons[icon_string])
                case _:
                    item.setIcon(0, self.icons["main"])
            self.file_tree.blockSignals(False)

            iterator += 1

        self.file_tree.sortByColumn(1, QtCore.Qt.SortOrder.AscendingOrder)
        if selected_item is not None:
            self.file_tree.setCurrentItem(selected_item)



    def _general_import_file(self, path = None):
        if path is None:
            path = Path("").resolve()

        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            #: Window Title.
            self.tr("Import File"),
            str(path.resolve()),
        )

        if path == '':
            return None, None

        with open(path, "rb") as file:
            data = file.read()

        return data, Path(path)

    def _general_export_file(self, file_name, data, path = None):
        if path is None:
            path = Path("").resolve()

        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            #: Window Title.
            self.tr("Export File"),
            f"{path}/{file_name}",
        )

        if path == '':
            return

        with open(path, "wb") as file:
            file.write(data)

    def _general_select_folder(self, path = None):
        if path is None:
            path = Path("").resolve()

        path = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            #: Window Title.
            self.tr("Select Folder"),
            str(path.resolve()),
            options = QtWidgets.QFileDialog.Option.ShowDirsOnly
        )

        if path == '':
            return
        
        return path

    @staticmethod
    def _grab_icon(file_path, index, icon_size):
        if index == 0:
            if icon_size is None:
                icon = QtGui.QPixmap(str(FILES_DIR / f'{file_path}.png'))
            else:
                icon = QtGui.QPixmap(*icon_size)
            icon.fill(QtCore.Qt.transparent)
            return icon

        icon_sheet = QtGui.QPixmap(str(FILES_DIR / f'{file_path}.png'))

        if icon_size is None:
            icon = icon_sheet
        else:
            num_columns = icon_sheet.width() // icon_size[0]

            index -= 1
            x = (index % num_columns) * icon_size[0]
            y = (index // num_columns) * icon_size[1]

            img_rect = QtCore.QRect(x, y, *icon_size)
            icon = icon_sheet.copy(img_rect)

        return icon

    @staticmethod
    def _icon_mask(base_icon, overlay_icon, alpha):
        base_icon = QtGui.QPixmap(base_icon)
        qp = QtGui.QPainter(base_icon)
        qp.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceAtop)

        qp.setOpacity(alpha)
        qp.drawPixmap(0, 0, overlay_icon)
        qp.end()

        return base_icon



class NumericTreeItem(QtWidgets.QTreeWidgetItem):
    def __lt__(self, other):
        column = self.treeWidget().sortColumn()
        text_self = self.text(column)
        text_other = other.text(column)
        
        try:
            return int(text_self) < int(text_other)
        except ValueError:
            return text_self < text_other



class IndexedItemDelegate(QtWidgets.QStyledItemDelegate):
    def paint(self, painter, option: QtWidgets.QStyleOptionViewItem, index):
        super().paint(painter, option, index)

        index_text = index.siblingAtColumn(1).data(QtCore.Qt.DisplayRole)
        if not index_text:
            return

        padding = 8
        text_width = painter.fontMetrics().horizontalAdvance(index_text)
        text_rect = option.rect.adjusted(option.rect.width() - (round(padding * 1.5) + text_width), 0, 0, 0)

        color_role = QtGui.QPalette.ColorRole.Highlight if option.state & QtWidgets.QStyle.StateFlag.State_Selected else QtGui.QPalette.ColorRole.Base
        color = option.palette.color(color_role)
        painter.setPen(QtCore.Qt.transparent)
        painter.setBrush(color)
        painter.drawRect(text_rect)

        text_rect = text_rect.adjusted(0, 0, -padding, 0)

        color_role = QtGui.QPalette.ColorRole.HighlightedText if option.state & QtWidgets.QStyle.StateFlag.State_Selected else QtGui.QPalette.ColorRole.ToolTipText
        painter.setPen(option.palette.color(color_role))
        painter.drawText(
            text_rect,
            QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter,
            str(index_text),
        )
