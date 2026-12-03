import os
import tempfile
import unittest

from remote_hosts import prepare_remote_hosts


def read_remote_hosts(data_folder: str) -> str:
    with open(f'{data_folder}/remote_hosts.cfg') as f:
        return f.read()


class RemoteHostsTestCase(unittest.TestCase):

    def test_should_create_remote_hosts(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, ['192.168.1.146'], allow_home_assistant=False)
            self.assertEqual('192.168.1.146\n', read_remote_hosts(tmp_dir))

    def test_should_create_empty_remote_hosts(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, None, allow_home_assistant=False)
            self.assertTrue(os.path.exists(f'{tmp_dir}/remote_hosts.cfg'))
            self.assertEqual('', read_remote_hosts(tmp_dir))

    def test_should_create_multiple_remote_hosts(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, ['192.168.1.145', 'github.com'], allow_home_assistant=False)
            self.assertEqual('192.168.1.145\ngithub.com\n', read_remote_hosts(tmp_dir))

    def test_should_overwrite_remote_hosts(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, ['192.168.1.146'], allow_home_assistant=False)
            prepare_remote_hosts(tmp_dir, ['github.com'], allow_home_assistant=False)
            self.assertEqual('github.com\n', read_remote_hosts(tmp_dir))

    def test_allows_home_assistant_by_default(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, None)
            self.assertEqual('homeassistant\n', read_remote_hosts(tmp_dir))

    def test_keeps_the_users_hosts_alongside_home_assistant(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, ['192.168.1.146'])
            self.assertEqual('192.168.1.146\nhomeassistant\n', read_remote_hosts(tmp_dir))

    def test_does_not_list_home_assistant_twice(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            prepare_remote_hosts(tmp_dir, ['homeassistant'])
            self.assertEqual('homeassistant\n', read_remote_hosts(tmp_dir))

if __name__ == '__main__':
    unittest.main()
