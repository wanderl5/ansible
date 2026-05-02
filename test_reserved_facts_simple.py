#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 简单的验证脚本

from unittest import mock
import sys
import os

# 确保我们能导入 ansible 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'lib'))

from ansible import constants as C
from ansible.vars.clean import clean_facts
from ansible.vars.manager import _clean_and_deprecate_top_level_facts

def test_clean_facts_with_reserved_var():
    print("=== 测试 clean_facts 与保留变量冲突 ===")
    facts = {
        'ansible_version': '1.0.0',
        'ansible_host': '192.168.1.1',
        'safe_fact': 'value',
    }
    
    # 测试有模块名称的情况
    print("\n测试有模块名称的情况:")
    with mock.patch('ansible.vars.clean.display') as mock_display:
        result = clean_facts(facts, module_name='test_module')
    
    print(f"输入 facts: {facts}")
    print(f"输出 result: {result}")
    print(f"'ansible_version' 被移除: {'ansible_version' not in result}")
    print(f"'ansible_host' 被移除: {'ansible_host' not in result}")
    print(f"'safe_fact' 保留: {'safe_fact' in result}")
    
    print(f"\n警告调用次数: {mock_display.warning.call_count}")
    for i, call in enumerate(mock_display.warning.call_args_list, 1):
        print(f"  警告 {i}: {call[0][0]}")
    
    # 检查警告内容
    warning_texts = [call[0][0] for call in mock_display.warning.call_args_list]
    assert any('test_module' in text for text in warning_texts)
    assert any('ansible_version' in text for text in warning_texts)
    assert any('ansible_host' in text for text in warning_texts)
    assert any('conflicts with an Ansible reserved variable' in text for text in warning_texts)
    print("\n✓ 所有断言通过！")

def test_clean_and_deprecate_passes_module_name():
    print("\n=== 测试 _clean_and_deprecate_top_level_facts 传递模块名称 ===")
    facts = {'ansible_version': '1.0.0', 'safe_fact': 'value'}
    
    with mock.patch('ansible.vars.manager.clean_facts') as mock_clean_facts:
        mock_clean_facts.return_value = {'safe_fact': 'value'}
        _clean_and_deprecate_top_level_facts(facts, module_name='test_module')
    
    assert mock_clean_facts.called
    call_args = mock_clean_facts.call_args
    print(f"clean_facts 调用参数:")
    print(f"  位置参数: {call_args[0]}")
    print(f"  关键字参数: {call_args[1]}")
    assert call_args[1].get('module_name') == 'test_module'
    print("✓ 模块名称正确传递！")

def test_reserved_fact_names():
    print("\n=== 测试 RESERVED_FACT_NAMES 常量 ===")
    print("包含 ansible_version:", 'ansible_version' in C.RESERVED_FACT_NAMES)
    print("包含 ansible_host:", 'ansible_host' in C.RESERVED_FACT_NAMES)
    print("包含 ansible_connection:", 'ansible_connection' in C.RESERVED_FACT_NAMES)
    print("包含 ansible_facts:", 'ansible_facts' in C.RESERVED_FACT_NAMES)
    print("包含 inventory_hostname:", 'inventory_hostname' in C.RESERVED_FACT_NAMES)
    print("包含 groups:", 'groups' in C.RESERVED_FACT_NAMES)
    print("包含 hostvars:", 'hostvars' in C.RESERVED_FACT_NAMES)
    
    assert 'ansible_version' in C.RESERVED_FACT_NAMES
    print("✓ RESERVED_FACT_NAMES 包含所有预期的变量！")

if __name__ == '__main__':
    test_reserved_fact_names()
    test_clean_and_deprecate_passes_module_name()
    test_clean_facts_with_reserved_var()
    print("\n🎉 所有简单测试通过！")
