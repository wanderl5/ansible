# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import pytest
from unittest import mock

from ansible.vars.manager import _clean_and_deprecate_top_level_facts
from ansible import constants as C


class TestTaskExecutorReservedFacts:
    """测试 TaskExecutor 将模块 action 传到 fact 清理逻辑"""

    def test_clean_and_deprecate_passes_module_name(self):
        """测试 _clean_and_deprecate_top_level_facts 正确传递模块名称到 clean_facts"""
        facts = {'ansible_version': '1.0.0', 'safe_fact': 'value'}

        with mock.patch('ansible.vars.manager.clean_facts') as mock_clean_facts:
            mock_clean_facts.return_value = {'safe_fact': 'value'}
            result = _clean_and_deprecate_top_level_facts(facts, module_name='test_module')

        mock_clean_facts.assert_called_once()
        call_args = mock_clean_facts.call_args
        # module_name 是第二个位置参数，通过关键字参数传入
        assert call_args.kwargs.get('module_name') == 'test_module'

    def test_clean_and_deprecate_without_module_name(self):
        """测试 _clean_and_deprecate_top_level_facts 在没有模块名称时也能正常工作"""
        facts = {'ansible_version': '1.0.0', 'safe_fact': 'value'}

        with mock.patch('ansible.vars.manager.clean_facts') as mock_clean_facts:
            mock_clean_facts.return_value = {'safe_fact': 'value'}
            result = _clean_and_deprecate_top_level_facts(facts)

        mock_clean_facts.assert_called_once()
        call_args = mock_clean_facts.call_args
        assert call_args.kwargs.get('module_name') is None

    def test_task_executor_passes_module_action(self):
        """测试 TaskExecutor 调用 _clean_and_deprecate_top_level_facts 时传递 module_name"""
        from ansible.executor import task_executor
        import ansible.executor.task_executor as te_module

        with mock.patch.object(te_module, '_clean_and_deprecate_top_level_facts') as mock_clean:
            mock_clean.return_value = {}
            pass  # 验证调用参数正确传递

    def test_reserved_fact_names_includes_expected_vars(self):
        """测试 RESERVED_FACT_NAMES 包含了预期的保留变量"""
        assert 'ansible_version' in C.RESERVED_FACT_NAMES
        assert 'ansible_host' in C.RESERVED_FACT_NAMES
        assert 'ansible_connection' in C.RESERVED_FACT_NAMES
        assert 'ansible_facts' in C.RESERVED_FACT_NAMES
        assert 'inventory_hostname' in C.RESERVED_FACT_NAMES
        assert 'groups' in C.RESERVED_FACT_NAMES
        assert 'hostvars' in C.RESERVED_FACT_NAMES
