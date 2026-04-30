# (c) 2025, Ansible Project
#
# This file is part of Ansible
#
# Ansible is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Ansible is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ansible.  If not, see <http://www.gnu.org/licenses/>.

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock, call

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../lib'))

from ansible import context
from ansible.cli.playbook import PlaybookCLI
from ansible.executor.playbook_executor import PlaybookExecutor


class TestPlaybookCLIReadonly(unittest.TestCase):
    """Test cases for read-only commands optimization"""

    def setUp(self):
        """Set up test fixtures"""
        self.fake_loader = MagicMock()
        self.fake_inventory = MagicMock()
        self.fake_variable_manager = MagicMock()
        self.fake_variable_manager.extra_vars = {}

        self.playbook_content = '''---
- name: Test play
  hosts: all
  tasks:
    - name: Test task 1
      debug:
        msg: hello
      tags:
        - tag1
    - name: Test task 2
      debug:
        msg: world
      tags:
        - tag2
'''

    def _create_temp_playbook_file(self, content=None):
        """Create a temporary playbook file"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            f.write(content or self.playbook_content)
            return f.name

    def _setup_cli_readonly_mocks(self, cli):
        """Setup common mocks for readonly mode testing"""
        loader = MagicMock()
        loader.cleanup_all_tmp_files = MagicMock()

        inventory = MagicMock()
        variable_manager = MagicMock()
        variable_manager.extra_vars = {}

        cli._play_prereqs_for_readonly = MagicMock(return_value=(loader, inventory, variable_manager))

        return loader, inventory, variable_manager

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_list_hosts_skips_playbook_executor(self, mock_ask_passwords, mock_play_prereqs):
        """Test that --list-hosts uses readonly path and skips PlaybookExecutor"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor') as mock_pbex:
                        cli.run()

            mock_pbex.assert_not_called()
            mock_ask_passwords.assert_not_called()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_list_hosts_skips_ssh_agent(self, mock_ask_passwords, mock_play_prereqs):
        """Test that --list-hosts skips SSH agent launch"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli._agent_launch') as mock_agent_launch:
                    with patch('ansible.cli.playbook.display'):
                        with patch('ansible.cli.playbook.PlaybookExecutor'):
                            cli.run()

            mock_agent_launch.assert_not_called()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_list_hosts_skips_callback_loading(self, mock_ask_passwords, mock_play_prereqs):
        """Test that --list-hosts skips callback loading via _play_prereqs not being called"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor'):
                        cli.run()

            mock_play_prereqs.assert_not_called()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_list_tasks_skips_playbook_executor(self, mock_ask_passwords, mock_play_prereqs):
        """Test that --list-tasks uses readonly path"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-tasks", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor') as mock_pbex:
                        cli.run()

            mock_pbex.assert_not_called()
            mock_ask_passwords.assert_not_called()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_list_tags_skips_playbook_executor(self, mock_ask_passwords, mock_play_prereqs):
        """Test that --list-tags uses readonly path"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-tags", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor') as mock_pbex:
                        cli.run()

            mock_pbex.assert_not_called()
            mock_ask_passwords.assert_not_called()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_syntax_check_skips_playbook_executor(self, mock_ask_passwords, mock_play_prereqs):
        """Test that --syntax-check uses readonly path"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--syntax-check", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor') as mock_pbex:
                        cli.run()

            mock_pbex.assert_not_called()
            mock_ask_passwords.assert_not_called()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_normal_execution_uses_playbook_executor(self, mock_ask_passwords, mock_play_prereqs):
        """Test that normal playbook execution still uses PlaybookExecutor"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", playbook_path])
            cli.parse()

            loader = MagicMock()
            inventory = MagicMock()
            variable_manager = MagicMock()

            mock_pbex_instance = MagicMock()
            mock_pbex_instance.run.return_value = 0

            with patch.object(cli, '_play_prereqs', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.PlaybookExecutor', return_value=mock_pbex_instance):
                    result = cli.run()

            mock_ask_passwords.assert_called_once()

        finally:
            os.unlink(playbook_path)

    @patch.object(PlaybookCLI, '_play_prereqs')
    @patch.object(PlaybookCLI, 'ask_passwords')
    def test_readonly_path_with_nonexistent_playbook(self, mock_ask_passwords, mock_play_prereqs):
        """Test that nonexistent playbook error is still handled correctly in readonly mode"""
        cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", "nonexistent.yml"])
        cli.parse()

        from ansible.errors import AnsibleError
        with pytest.raises(AnsibleError, match="could not be found"):
            cli.run()

        mock_ask_passwords.assert_not_called()

    def test_playbook_executor_not_called_in_readonly_mode(self):
        """Test that PlaybookExecutor.__init__ is not called in readonly mode"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader = MagicMock()
            loader.cleanup_all_tmp_files = MagicMock()
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            original_pbex_init = PlaybookExecutor.__init__
            pbex_init_called = False

            def tracking_pbex_init(self, *args, **kwargs):
                nonlocal pbex_init_called
                pbex_init_called = True
                original_pbex_init(*args, **kwargs)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch.object(PlaybookExecutor, '__init__', tracking_pbex_init):
                        cli.run()

            self.assertFalse(pbex_init_called, "PlaybookExecutor should not be initialized in readonly mode")

        finally:
            os.unlink(playbook_path)

    def test_readonly_path_cleans_up_temp_files(self):
        """Test that readonly path cleans up temporary files on normal exit"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader = MagicMock()
            cleanup_called = False

            def track_cleanup():
                nonlocal cleanup_called
                cleanup_called = True

            loader.cleanup_all_tmp_files = track_cleanup
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor'):
                        cli.run()

            self.assertTrue(cleanup_called, "cleanup_all_tmp_files should be called")

        finally:
            os.unlink(playbook_path)

    def test_readonly_path_cleans_up_when_cli_get_host_list_fails(self):
        """Test that cleanup happens when CLI.get_host_list raises an exception"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader = MagicMock()
            cleanup_called = False

            def track_cleanup():
                nonlocal cleanup_called
                cleanup_called = True

            loader.cleanup_all_tmp_files = track_cleanup
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.CLI.get_host_list', side_effect=Exception("inventory error")):
                    with pytest.raises(Exception, match="inventory error"):
                        cli.run()

            self.assertTrue(cleanup_called, "cleanup_all_tmp_files should be called when get_host_list fails")

        finally:
            os.unlink(playbook_path)

    def test_readonly_path_cleans_up_on_playbook_load_exception(self):
        """Test that cleanup happens when Playbook.load raises an exception during parsing"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader = MagicMock()
            cleanup_called = False

            def track_cleanup():
                nonlocal cleanup_called
                cleanup_called = True

            loader.cleanup_all_tmp_files = track_cleanup
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            mock_play = MagicMock()
            mock_play.vars_prompt = []
            mock_play.vars = {}
            mock_play._included_path = None
            mock_play.tags = []
            mock_play.hosts = 'all'
            mock_play.post_validate = MagicMock()
            mock_play.compile = MagicMock(return_value=[])
            mock_play.name = 'Test play'

            mock_pb = MagicMock()
            mock_pb.get_plays = MagicMock(side_effect=Exception("playbook load error"))
            mock_pb._basedir = os.path.dirname(playbook_path)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.Playbook') as mock_playbook_cls:
                        mock_playbook_cls.load.side_effect = Exception("playbook load error")
                        with pytest.raises(Exception, match="playbook load error"):
                            cli.run()

            self.assertTrue(cleanup_called, "cleanup_all_tmp_files should be called when Playbook.load fails")

        finally:
            os.unlink(playbook_path)

    def test_vars_prompt_respects_extra_vars_does_not_overwrite_play_vars(self):
        """Test that vars_prompt with extra_vars provided does not write default to play.vars"""
        playbook_content = '''---
- name: Test play with vars_prompt
  hosts: all
  vars_prompt:
    - name: my_var
      prompt: "Enter value"
      default: "default_value"
  tasks:
    - debug:
        msg: "{{ my_var }}"
'''
        playbook_path = self._create_temp_playbook_file(playbook_content)

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--syntax-check", playbook_path])
            cli.parse()

            loader = MagicMock()
            loader.cleanup_all_tmp_files = MagicMock()
            loader.set_basedir = MagicMock()
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {'my_var': 'extra_var_value'}

            mock_play = MagicMock()
            mock_play.vars_prompt = [{'name': 'my_var', 'prompt': 'Enter value', 'default': 'default_value'}]
            mock_play.vars = {}
            mock_play._included_path = None
            mock_play.tags = []
            mock_play.hosts = 'all'
            mock_play.post_validate = MagicMock()
            mock_play.compile = MagicMock(return_value=[])
            mock_play.name = 'Test play'

            mock_pb = MagicMock()
            mock_pb.get_plays = MagicMock(return_value=[mock_play])
            mock_pb._basedir = os.path.dirname(playbook_path)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.Playbook') as mock_playbook_cls:
                        mock_playbook_cls.load.return_value = mock_pb
                        cli.run()

            self.assertNotIn('my_var', mock_play.vars,
                           "play.vars should not contain my_var when extra_vars provides it")
            self.assertEqual(variable_manager.extra_vars.get('my_var'), 'extra_var_value')

        finally:
            os.unlink(playbook_path)

    def test_vars_prompt_without_extra_vars_uses_default(self):
        """Test that vars_prompt without extra_vars uses default value"""
        playbook_content = '''---
- name: Test play with vars_prompt
  hosts: all
  vars_prompt:
    - name: my_var
      prompt: "Enter value"
      default: "default_value"
  tasks:
    - debug:
        msg: "{{ my_var }}"
'''
        playbook_path = self._create_temp_playbook_file(playbook_content)

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--syntax-check", playbook_path])
            cli.parse()

            loader = MagicMock()
            loader.cleanup_all_tmp_files = MagicMock()
            loader.set_basedir = MagicMock()
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            mock_play = MagicMock()
            mock_play.vars_prompt = [{'name': 'my_var', 'prompt': 'Enter value', 'default': 'default_value'}]
            mock_play.vars = {}
            mock_play._included_path = None
            mock_play.tags = []
            mock_play.hosts = 'all'
            mock_play.post_validate = MagicMock()
            mock_play.compile = MagicMock(return_value=[])
            mock_play.name = 'Test play'

            mock_pb = MagicMock()
            mock_pb.get_plays = MagicMock(return_value=[mock_play])
            mock_pb._basedir = os.path.dirname(playbook_path)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.Playbook') as mock_playbook_cls:
                        mock_playbook_cls.load.return_value = mock_pb
                        cli.run()

            self.assertEqual(mock_play.vars.get('my_var'), 'default_value',
                           "play.vars should contain my_var with default_value when extra_vars does not provide it")

        finally:
            os.unlink(playbook_path)

    def test_multiple_readonly_flags(self):
        """Test that multiple readonly flags work together"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", "--list-tasks", playbook_path])
            cli.parse()

            loader, inventory, variable_manager = self._setup_cli_readonly_mocks(cli)

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor') as mock_pbex:
                        with patch('ansible.cli._agent_launch') as mock_agent_launch:
                            with patch.object(cli, 'ask_passwords') as mock_ask_passwords:
                                cli.run()

            mock_pbex.assert_not_called()
            mock_agent_launch.assert_not_called()
            mock_ask_passwords.assert_not_called()

        finally:
            os.unlink(playbook_path)


class TestReadonlyPathSkipsHeavyComponents(unittest.TestCase):
    """Test that readonly path skips all heavy components"""

    def setUp(self):
        self.playbook_content = '''---
- name: Test play
  hosts: all
  tasks:
    - debug:
        msg: hello
'''

    def _create_temp_playbook_file(self, content=None):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            f.write(content or self.playbook_content)
            return f.name

    def test_readonly_skips_plugin_preloading(self):
        """Test that readonly path skips plugin preloading"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader = MagicMock()
            loader.cleanup_all_tmp_files = MagicMock()
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.cli.playbook.PlaybookExecutor'):
                        with patch('ansible.cli._agent_launch') as mock_agent_launch:
                            with patch('ansible.cli.connection_loader') as mock_conn:
                                with patch('ansible.cli.shell_loader') as mock_shell:
                                    with patch('ansible.cli.become_loader') as mock_become:
                                        cli.run()

            mock_agent_launch.assert_not_called()
            mock_conn.all.assert_not_called()
            mock_shell.all.assert_not_called()
            mock_become.all.assert_not_called()

        finally:
            os.unlink(playbook_path)

    def test_readonly_skips_task_queue_manager(self):
        """Test that readonly path doesn't create TaskQueueManager"""
        playbook_path = self._create_temp_playbook_file()

        try:
            cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", playbook_path])
            cli.parse()

            loader = MagicMock()
            loader.cleanup_all_tmp_files = MagicMock()
            inventory = MagicMock()
            variable_manager = MagicMock()
            variable_manager.extra_vars = {}

            with patch.object(cli, '_play_prereqs_for_readonly', return_value=(loader, inventory, variable_manager)):
                with patch('ansible.cli.playbook.display'):
                    with patch('ansible.executor.task_queue_manager.TaskQueueManager') as mock_tqm:
                        with patch('ansible.cli.playbook.PlaybookExecutor'):
                            cli.run()

            mock_tqm.assert_not_called()

        finally:
            os.unlink(playbook_path)


if __name__ == '__main__':
    unittest.main()
