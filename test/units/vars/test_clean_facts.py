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

        warning_calls = [call[0][0] for call in mock_display.warning.call_args_list]
        assert len(warning_calls) == 2

        assert any(
            "Module 'test_module' returned fact 'ansible_version' which will override the Ansible reserved variable of the same name."
            in call for call in warning_calls
        )
        assert any(
            "Module 'test_module' returned fact 'ansible_host' which will override the Ansible reserved variable of the same name."
            in call for call in warning_calls
        )

    def test_clean_facts_without_module_name(self):
        facts = {
            'ansible_version': '1.0.0',
        }

        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts)

        assert 'ansible_version' not in result
        warning_calls = [call[0][0] for call in mock_display.warning.call_args_list]
        assert len(warning_calls) == 1
        assert (
            "Found fact 'ansible_version' which will override the Ansible reserved variable of the same name."
            in warning_calls[0]
        )

    def test_clean_facts_no_conflict(self):
        facts = {
            'custom_fact': 'value',
            'another_fact': 'another_value',
        }

        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts, module_name='test_module')

        assert result == facts
        for call in mock_display.warning.call_args_list:
            assert 'override' not in call[0][0]
            assert 'conflicts' not in call[0][0]

    def test_clean_facts_with_ansible_facts_key(self):
        facts = {
            'ansible_facts': {'nested': 'value'},
            'safe_fact': 'value',
        }

        with mock.patch('ansible.vars.clean.display') as mock_display:
            result = clean_facts(facts, module_name='test_module')

        assert 'ansible_facts' not in result
        assert 'safe_fact' in result
        warning_calls = [call[0][0] for call in mock_display.warning.call_args_list]
        assert len(warning_calls) == 1
        assert "Module 'test_module' returned fact 'ansible_facts' which will override the Ansible reserved variable of the same name." in warning_calls[0]

    def test_reserved_fact_names_contains_internal_vars(self):
        assert 'ansible_version' in C.RESERVED_FACT_NAMES
        assert 'ansible_host' in C.RESERVED_FACT_NAMES
        assert 'ansible_connection' in C.RESERVED_FACT_NAMES
        assert 'ansible_facts' in C.RESERVED_FACT_NAMES
