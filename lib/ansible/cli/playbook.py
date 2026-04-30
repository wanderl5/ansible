#!/usr/bin/env python
# (c) 2012, Michael DeHaan <michael.dehaan@gmail.com>
# Copyright: (c) 2018, Ansible Project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# PYTHON_ARGCOMPLETE_OK

from __future__ import annotations

# ansible.cli needs to be imported first, to ensure the source bin/* scripts run that code first
from ansible.cli import CLI

import os
import stat

from ansible import constants as C
from ansible import context
from ansible.cli.arguments import option_helpers as opt_help
from ansible.errors import AnsibleError
from ansible.executor.playbook_executor import PlaybookExecutor
from ansible.module_utils.common.text.converters import to_bytes
from ansible.parsing.dataloader import DataLoader
from ansible.playbook.block import Block
from ansible.plugins.loader import add_all_plugin_dirs
from ansible.utils.collection_loader import AnsibleCollectionConfig
from ansible.utils.collection_loader._collection_finder import _get_collection_name_from_path, _get_collection_playbook_path
from ansible.utils.display import Display


display = Display()


class PlaybookCLI(CLI):
    """ the tool to run *Ansible playbooks*, which are a configuration and multinode deployment system.
        See the project home page (https://docs.ansible.com) for more information. """

    name = 'ansible-playbook'

    USES_CONNECTION = True

    def init_parser(self):

        # create parser for CLI options
        super(PlaybookCLI, self).init_parser(
            desc="Runs Ansible playbooks, executing the defined tasks on the targeted hosts.")

        opt_help.add_connect_options(self.parser)
        opt_help.add_meta_options(self.parser)
        opt_help.add_runas_options(self.parser)
        opt_help.add_subset_options(self.parser)
        opt_help.add_check_options(self.parser)
        opt_help.add_inventory_options(self.parser)
        opt_help.add_runtask_options(self.parser)
        opt_help.add_vault_options(self.parser)
        opt_help.add_fork_options(self.parser)
        opt_help.add_module_options(self.parser)

        # ansible playbook specific opts
        self.parser.add_argument('--syntax-check', dest='syntax', action='store_true',
                                 help="perform a syntax check on the playbook, but do not execute it")
        self.parser.add_argument('--list-tasks', dest='listtasks', action='store_true',
                                 help="list all tasks that would be executed")
        self.parser.add_argument('--list-tags', dest='listtags', action='store_true',
                                 help="list all available tags")
        self.parser.add_argument('--step', dest='step', action='store_true',
                                 help="one-step-at-a-time: confirm each task before running")
        self.parser.add_argument('--start-at-task', dest='start_at_task',
                                 help="start the playbook at the task matching this name")
        self.parser.add('--list-hosts', dest='listhosts', action='store_true',
                        help="list all hosts that would execute a playbook")
        self.parser.add_argument('args', help='Playbook(s)', metavar='playbook', nargs='+')

    def post_process_args(self, options):

        # for listing, we need to know if user had tag input
        # capture here as parent function sets defaults for tags
        havetags = bool(options.tags or options.skip_tags)

        options = super(PlaybookCLI, self).post_process_args(options)

        if options.listtags:
            # default to all tags (including never), when listing tags
            # unless user specified tags
            if not havetags:
                options.tags = ['never', 'all']

        display.verbosity = options.verbosity
        self.validate_conflicts(options, runas_opts=True, fork_opts=True)

        return options

    def run(self):

        super(PlaybookCLI, self).run()

        sshpass = None
        becomepass = None
        passwords = {}

        b_playbook_dirs = []
        for playbook in context.CLIARGS['args']:

            resource = _get_collection_playbook_path(playbook)
            if resource is not None:
                playbook_collection = resource[2]
            else:
                if not os.path.exists(playbook):
                    raise AnsibleError("the playbook: %s could not be found" % playbook)
                if not (os.path.isfile(playbook) or stat.S_ISFIFO(os.stat(playbook).st_mode)):
                    raise AnsibleError("the playbook: %s does not appear to be a file" % playbook)

                playbook_collection = _get_collection_name_from_path(playbook)

            if not playbook_collection:
                b_playbook_dir = os.path.dirname(os.path.abspath(to_bytes(playbook, errors='surrogate_or_strict')))
                add_all_plugin_dirs(b_playbook_dir)
                b_playbook_dirs.append(b_playbook_dir)

        if b_playbook_dirs:
            AnsibleCollectionConfig.playbook_paths = b_playbook_dirs

        is_readonly = context.CLIARGS['listhosts'] or context.CLIARGS['listtasks'] or \
                      context.CLIARGS['listtags'] or context.CLIARGS['syntax']

        if not is_readonly:
            (sshpass, becomepass) = self.ask_passwords()
            passwords = {'conn_pass': sshpass, 'become_pass': becomepass}

        if is_readonly:
            loader, inventory, variable_manager = self._play_prereqs_for_readonly()
        else:
            loader, inventory, variable_manager = self._play_prereqs()

        CLI.get_host_list(inventory, context.CLIARGS['subset'])

        if is_readonly:
            return self._run_readonly(loader, inventory, variable_manager)

        pbex = PlaybookExecutor(playbooks=context.CLIARGS['args'], inventory=inventory,
                                variable_manager=variable_manager, loader=loader,
                                passwords=passwords)

        return pbex.run()

    def _play_prereqs_for_readonly(self):
        """
        只读模式的轻量级前置准备，跳过SSH agent启动、connection/become/shell插件预加载等
        """
        options = context.CLIARGS

        loader = DataLoader()

        basedir = options.get('basedir', False)
        if basedir:
            loader.set_basedir(basedir)
            add_all_plugin_dirs(basedir)
            AnsibleCollectionConfig.playbook_paths = basedir

        vault_ids = list(options.get('vault_ids', []) or [])
        default_vault_ids = C.DEFAULT_VAULT_IDENTITY_LIST
        vault_ids = default_vault_ids + vault_ids

        vault_secrets = CLI.setup_vault_secrets(loader,
                                                vault_ids=vault_ids,
                                                vault_password_files=list(options.get('vault_password_files') or []),
                                                ask_vault_pass=options.get('ask_vault_pass', False),
                                                auto_prompt=False)
        loader.set_vault_secrets(vault_secrets)

        inventory = self._get_inventory(options, loader)

        variable_manager = self._get_variable_manager(options, loader, inventory)

        if options.get('flush_cache'):
            CLI._flush_cache(inventory, variable_manager)

        return loader, inventory, variable_manager

    def _get_inventory(self, options, loader):
        """Create inventory manager for readonly mode"""
        from ansible.inventory.manager import InventoryManager
        return InventoryManager(loader=loader, sources=options.get('inventory') or [], cache=(not options.get('flush_cache')))

    def _get_variable_manager(self, options, loader, inventory):
        """Create variable manager for readonly mode"""
        from ansible.vars.manager import VariableManager
        return VariableManager(loader=loader, inventory=inventory, version_info=CLI.version_info(gitinfo=False))

    def _run_readonly(self, loader, inventory, variable_manager):
        """
        只读模式的轻量处理路径，直接完成解析和显示，跳过PlaybookExecutor
        """
        from ansible.playbook import Playbook
        from ansible._internal._templating._engine import TemplateEngine
        from ansible.utils.collection_loader import AnsibleCollectionConfig
        from ansible.utils.collection_loader._collection_finder import _get_collection_name_from_path, _get_collection_playbook_path

        entrylist = []

        try:
            for playbook_path in context.CLIARGS['args']:

                resource = _get_collection_playbook_path(playbook_path)
                if resource is not None:
                    pb_path = resource[1]
                    playbook_collection = resource[2]
                else:
                    pb_path = playbook_path
                    playbook_collection = _get_collection_name_from_path(playbook_path)

                if playbook_collection:
                    display.v("running playbook inside collection {0}".format(playbook_collection))
                    AnsibleCollectionConfig.default_collection = playbook_collection
                else:
                    AnsibleCollectionConfig.default_collection = None

                pb = Playbook.load(pb_path, variable_manager=variable_manager, loader=loader)

                entry = {'playbook': pb_path}
                entry['plays'] = []

                plays = pb.get_plays()
                display.vv(u'%d plays in %s' % (len(plays), pb_path))

                for play in plays:
                    if play._included_path is not None:
                        loader.set_basedir(play._included_path)
                    else:
                        loader.set_basedir(pb._basedir)

                    inventory.remove_restriction()

                    all_vars = variable_manager.get_vars(play=play)
                    templar = TemplateEngine(loader=loader, variables=all_vars)
                    setattr(play, 'vars_prompt', templar.template(play.vars_prompt))

                    if play.vars_prompt:
                        for var in play.vars_prompt:
                            vname = var['name']
                            default = var.get("default", None)
                            if vname not in variable_manager.extra_vars:
                                play.vars[vname] = default

                    all_vars = variable_manager.get_vars(play=play)
                    templar = TemplateEngine(loader=loader, variables=all_vars)
                    play.post_validate(templar)

                    if context.CLIARGS['syntax']:
                        continue

                    entry['plays'].append(play)

                if entry:
                    entrylist.append(entry)

            if isinstance(entrylist, list):
                for p in entrylist:

                    display.display('\nplaybook: %s' % p['playbook'])
                    for idx, play in enumerate(p['plays']):
                        if play._included_path is not None:
                            loader.set_basedir(play._included_path)
                        else:
                            pb_dir = os.path.realpath(os.path.dirname(p['playbook']))
                            loader.set_basedir(pb_dir)

                        try:
                            host_list = ','.join(play.hosts)
                        except TypeError:
                            host_list = ''

                        msg = "\n  play #%d (%s): %s" % (idx + 1, host_list, play.name)
                        mytags = set(play.tags)
                        msg += '\tTAGS: [%s]' % (','.join(mytags))

                        if context.CLIARGS['listhosts']:
                            playhosts = set(inventory.get_hosts(play.hosts))
                            msg += "\n    pattern: %s\n    hosts (%d):" % (play.hosts, len(playhosts))
                            for host in playhosts:
                                msg += "\n      %s" % host

                        display.display(msg)

                        all_tags = set()
                        if context.CLIARGS['listtags'] or context.CLIARGS['listtasks']:
                            taskmsg = ''
                            if context.CLIARGS['listtasks']:
                                taskmsg = '    tasks:\n'

                            def _process_block(b):
                                taskmsg = ''
                                for task in b.block:
                                    if isinstance(task, Block):
                                        taskmsg += _process_block(task)
                                    else:
                                        if task.action in C._ACTION_META and task.implicit:
                                            continue

                                        all_tags.update(task.tags)
                                        if context.CLIARGS['listtasks']:
                                            cur_tags = list(mytags.union(set(task.tags)))
                                            cur_tags.sort()
                                            if task.name:
                                                taskmsg += "      %s" % task.get_name()
                                            else:
                                                taskmsg += "      %s" % task.action
                                            taskmsg += "\tTAGS: [%s]\n" % ', '.join(cur_tags)

                                return taskmsg

                            all_vars = variable_manager.get_vars(play=play)
                            for block in play.compile():
                                block = block.filter_tagged_tasks(all_vars)
                                if not block.has_tasks():
                                    continue
                                taskmsg += _process_block(block)

                            if context.CLIARGS['listtags']:
                                cur_tags = list(mytags.union(all_tags))
                                cur_tags.sort()
                                taskmsg += "      TASK TAGS: [%s]\n" % ', '.join(cur_tags)

                            display.display(taskmsg)

            if context.CLIARGS['syntax']:
                display.display("No issues encountered")
                return 0

            return 0
        finally:
            loader.cleanup_all_tmp_files()


def main(args=None):
    PlaybookCLI.cli_executor(args)


if __name__ == '__main__':
    main()
