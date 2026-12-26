import tempfile,unittest
from pathlib import Path
from argus_assistant.file_management import copy_file,create_folder


class FileActionTests(unittest.TestCase):
    def test_approval_copy_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            source=root/'test.txt';source.write_bytes(b'local test')
            destination=root/'dest';destination.mkdir()
            with self.assertRaises(PermissionError):copy_file(source,destination)
            self.assertFalse((destination/source.name).exists())
            target=copy_file(source,destination,True)
            self.assertEqual(target.read_bytes(),b'local test')
            self.assertEqual(source.read_bytes(),b'local test')
            source.write_bytes(b'new source content')
            with self.assertRaises(FileExistsError):copy_file(source,destination,True)
            self.assertEqual(target.read_bytes(),b'local test')

    def test_approved_new_folder_and_path_validation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            with self.assertRaises(PermissionError):create_folder(root,'new')
            self.assertTrue(create_folder(root,'new',True).is_dir())
            with self.assertRaises(FileExistsError):create_folder(root,'new',True)
            for name in ('../escape','CON','test:stream','trailing.','bad/name'):
                with self.assertRaises(ValueError):create_folder(root,name,True)

    def test_source_symlink_denied(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            source=root/'source';source.write_bytes(b'test')
            link=root/'link';dest=root/'dest';dest.mkdir()
            try:link.symlink_to(source)
            except OSError:self.skipTest('Symlink creation not permitted')
            with self.assertRaises(ValueError):copy_file(link,dest,True)
            self.assertFalse((dest/'link').exists())
