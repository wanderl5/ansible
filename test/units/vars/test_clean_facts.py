# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import pytest
from unittest import mock

from ansible import constants as C
from ansible.vars.clean import clean_facts


class TestCleanFactsReservedVars:
    def test_clean_facts_with_reserved_var_conflict(self):
        facts = {
            'ansible_version': '1.0.0',
            'ansible_host': '192.168.1.1',
            'safe_fact': 'value',
        }
        
        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts, module_name='test_module')
        
        assert 'ansible_version' not in result
        assert 'ansible_host' not in result
        assert 'safe_fact' in result
        assert result['safe_fact'] == 'value'
        
        assert mock_display.warning.call_count == 2
        warning_calls = [call[0][0] for call in mock_display.warning.call_args_list]
        assert any('ansible_version' in call for call in warning_calls)
        assert any('ansible_host' in call for call in warning_calls)
        assert any('test_module' in call for call in warning_calls)
        assert any('conflicts with an Ansible reserved variable' in call for call in warning_calls)

    def test_clean_facts_without_module_name(self):
        facts = {
            'ansible_version': '1.0.0',
        }
        
        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts)
        
        assert 'ansible_version' not in result
        assert mock_display.warning.called
        assert 'conflicts with an Ansible reserved variable' in mock_display.warning.call_args[0][0]

    def test_clean_facts_no_conflict(self):
        facts = {
            'custom_fact': 'value',
            'another_fact': 'another_value',
        }
        
        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts, module_name='test_module')
        
        assert result == facts
        # 检查没有输出保留变量冲突的警告
        for call in mock_display.warning.call_args_list:
            assert 'conflicts with an Ansible reserved variable' not in call[0][0]

    def test_clean_facts_with_ansible_facts_key(self):
        facts = {
            'ansible_facts': {'nested': 'value'},
            'safe_fact': 'value',
        }
        
        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts, module_name='test_module')
        
        assert 'ansible_facts' not in result
        assert 'safe_fact' in result
        assert mock_display.warning.called
        assert any('ansible_facts' in call[0][0] for call in mock_display.warning.call_args_list)

    def test_reserved_fact_names_contains_internal_vars(self):
        assert 'ansible_version' in C.RESERVED_FACT_NAMES
        assert 'ansible_host' in C.RESERVED_FACT_NAMES
        assert 'ansible_connection' in C.RESERVED_FACT_NAMES
        assert 'ansible_facts' in C.RESERVED_FACT_NAMES
