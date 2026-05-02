# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import pytest

from ansible import constants as C
from ansible.vars.clean import clean_facts


class TestCleanFactsReservedVars:
    def test_clean_facts_with_reserved_var_conflict(self, caplog):
        facts = {
            'ansible_version': '1.0.0',
            'ansible_host': '192.168.1.1',
            'safe_fact': 'value',
        }
        
        result = clean_facts(facts, module_name='test_module')
        
        assert 'ansible_version' not in result
        assert 'ansible_host' not in result
        assert 'safe_fact' in result
        assert result['safe_fact'] == 'value'
        
        assert 'ansible_version' in caplog.text
        assert 'ansible_host' in caplog.text
        assert 'test_module' in caplog.text
        assert 'conflicts with an Ansible reserved variable' in caplog.text

    def test_clean_facts_without_module_name(self, caplog):
        facts = {
            'ansible_version': '1.0.0',
        }
        
        result = clean_facts(facts)
        
        assert 'ansible_version' not in result
        assert 'conflicts with an Ansible reserved variable' in caplog.text

    def test_clean_facts_no_conflict(self, caplog):
        facts = {
            'custom_fact': 'value',
            'another_fact': 'another_value',
        }
        
        result = clean_facts(facts, module_name='test_module')
        
        assert result == facts
        assert 'conflicts with an Ansible reserved variable' not in caplog.text

    def test_clean_facts_with_ansible_facts_key(self, caplog):
        facts = {
            'ansible_facts': {'nested': 'value'},
            'safe_fact': 'value',
        }
        
        result = clean_facts(facts, module_name='test_module')
        
        assert 'ansible_facts' not in result
        assert 'safe_fact' in result
        assert 'conflicts with an Ansible reserved variable' in caplog.text

    def test_reserved_fact_names_contains_internal_vars(self):
        assert 'ansible_version' in C.RESERVED_FACT_NAMES
        assert 'ansible_host' in C.RESERVED_FACT_NAMES
        assert 'ansible_connection' in C.RESERVED_FACT_NAMES
        assert 'ansible_facts' in C.RESERVED_FACT_NAMES
