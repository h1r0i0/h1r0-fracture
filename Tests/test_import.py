"""Exercise filesystem and task decisions without an installed Unreal Editor."""
from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from Tools import ImportP1 as importer


class ImportTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for item in importer.sources("all"):
            path = self.root / "Artifacts" / item
            path.parent.mkdir(exist_ok=True, parents=True)
            header = (b"Kaydara FBX Binary  \x00\x1a\x00" if item.endswith(".fbx") else
                      bytes.fromhex("89504e470d0a1a0a0000000d494844520000060000000600"))
            path.write_bytes(header + bytes(64))
        self.api = MagicMock()
        self.tools = self.api.AssetToolsHelpers.get_asset_tools.return_value
        self.registry = self.api.AssetRegistryHelpers.get_asset_registry.return_value
        context = patch.dict("sys.modules", unreal=self.api)
        context.start()
        self.addCleanup(context.stop)

    def test_groups(self):
        self.assertEqual(3, len(importer.plan(self.root)))
        tasks = importer.plan(self.root, "all")
        self.assertEqual(20, len({dest for _, dest, _ in tasks}))
        self.assertEqual(6, sum(kind == "Texture2D" for _, _, kind in tasks))
        with self.assertRaises(ValueError):
            importer.plan(self.root, "../Other")

    def test_dry_run(self):
        output = io.StringIO()
        with patch.object(importer, "ROOT", self.root), redirect_stdout(output):
            importer.main(["--check", "--group", "hands"])
        self.assertIn("SK_Viewmodel.fbx", output.getvalue())
        self.tools.import_asset_tasks.assert_not_called()

    def test_validation(self):
        tasks = importer.plan(self.root, "optimized")
        for path in (tasks[0][0], tasks[2][0]):
            old = path.read_bytes()
            path.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                importer.plan(self.root, "optimized")
            path.write_bytes(old)
        tasks[-1][0].unlink()
        with self.assertRaises(FileNotFoundError):
            importer.plan(self.root, "optimized")

    def test_changed_input(self):
        tasks = importer.plan(self.root, "hands")
        path = tasks[0][0]
        path.write_bytes(path.read_bytes() + b"change")
        self.assertNotEqual(tasks, importer.plan(self.root, "hands"))
        self.registry.get_assets_by_path.return_value = []
        with self.assertRaises(RuntimeError):
            importer.execute(tasks)
        self.tools.import_asset_tasks.assert_not_called()

    def test_partial_batch_fails_before_import(self):
        existing = SimpleNamespace(asset_name="Other", asset_class_path=SimpleNamespace(asset_name="StaticMesh"))
        self.registry.get_assets_by_path.side_effect = [[], [existing]]
        with self.assertRaises(RuntimeError):
            importer.execute(importer.plan(self.root))
        self.tools.import_asset_tasks.assert_not_called()

    def test_initial_and_repeat(self):
        tasks = importer.plan(self.root, "patrol")
        existing = SimpleNamespace(asset_name="SK_Patrol", asset_class_path=SimpleNamespace(asset_name="SkeletalMesh"))
        self.registry.get_assets_by_path.side_effect = [[], [existing]]
        task = self.api.AssetImportTask.return_value
        task.get_editor_property.return_value = ["imported"]
        loaded = self.api.load_asset.return_value
        loaded.get_name.return_value = "SK_Patrol"
        loaded.get_class.return_value.get_name.return_value = "SkeletalMesh"
        importer.execute(tasks)
        importer.execute(tasks)
        task.set_editor_property.assert_any_call("replace_existing", False)
        self.tools.import_asset_tasks.assert_called_once_with([task])


if __name__ == "__main__":
    unittest.main()
