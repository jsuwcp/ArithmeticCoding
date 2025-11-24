#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
短字符串压缩测试套件
专门针对大量相似的 ~100 字节字符串的压缩场景
"""

import os
import sys
import io
import time
from typing import List, Tuple, Dict

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arithmetic_coding.bit_io import BitOutputStream, BitInputStream
from arithmetic_coding.frequency_table import SimpleFrequencyTable
from arithmetic_coding.arithmetic_coder import ArithmeticEncoder, ArithmeticDecoder
from arithmetic_coding.ppm_model import PpmModel
from arithmetic_coding.ppm_training import train_ppm_model
from arithmetic_coding.main import encode_symbol, decode_symbol


class ShortStringCompressor:
    """短字符串压缩器 - 针对相似短字符串优化"""
    
    def __init__(self, model_type='ppm', order=3):
        """
        初始化压缩器
        :param model_type: 'simple' (0阶) 或 'ppm' (多阶)
        :param order: PPM 阶数
        """
        self.model_type = model_type
        self.order = order
        self.trained_model = None
        self.freq_table = None
    
    def train(self, training_strings: List[bytes], verbose=False):
        """
        使用训练数据集训练模型
        :param training_strings: 训练字符串列表
        :param verbose: 是否显示训练详情
        """
        # 合并所有训练数据
        combined_data = b''.join(training_strings)
        
        if verbose:
            print(f"\n[训练] 模型类型: {self.model_type.upper()}")
            print(f"[训练] 训练样本数: {len(training_strings)}")
            print(f"[训练] 总字节数: {len(combined_data)}")
        
        if self.model_type == 'simple':
            # 0阶模型：统计字符频率
            if verbose:
                print(f"[训练] 正在统计字符频率...")
            
            freqs = [1] * 257  # Laplace 平滑，避免零频率
            for b in combined_data:
                freqs[b] += 1
            freqs[256] = 1  # EOF 符号
            
            self.freq_table = SimpleFrequencyTable(freqs)
            
            if verbose:
                # 显示前10个最常见字符
                char_counts = [(i, freqs[i]) for i in range(256)]
                char_counts.sort(key=lambda x: x[1], reverse=True)
                print(f"[训练] 最常见的10个字符:")
                for i, (char_code, count) in enumerate(char_counts[:10]):
                    char_repr = chr(char_code) if 32 <= char_code < 127 else f"\\x{char_code:02x}"
                    print(f"        {i+1}. '{char_repr}' (0x{char_code:02x}): {count} 次")
            
        elif self.model_type == 'ppm':
            # 多阶模型：训练 PPM
            if verbose:
                print(f"[训练] PPM 阶数: {self.order}")
                print(f"[训练] 正在构建上下文树...")
            
            self.trained_model = train_ppm_model(combined_data, self.order)
            
            if verbose:
                print(f"[训练] 训练完成！")
    
    def compress(self, data: bytes) -> bytes:
        """压缩单个字符串"""
        output_buffer = io.BytesIO()
        bit_out = BitOutputStream(output_buffer)
        enc = ArithmeticEncoder(32, bit_out)
        
        if self.model_type == 'simple':
            for b in data:
                enc.write(self.freq_table, b)
            enc.write(self.freq_table, 256)  # EOF
            
        elif self.model_type == 'ppm':
            history = []
            for b in data:
                encode_symbol(self.trained_model, history, b, enc)
                history.append(b)
                if len(history) > self.order:
                    history.pop(0)
            encode_symbol(self.trained_model, history, 256, enc)
        
        enc.finish()
        bit_out.close()
        return output_buffer.getvalue()
    
    def decompress(self, compressed: bytes) -> bytes:
        """解压单个字符串"""
        input_buffer = io.BytesIO(compressed)
        bit_in = BitInputStream(input_buffer)
        dec = ArithmeticDecoder(32, bit_in)
        
        decoded = bytearray()
        
        if self.model_type == 'simple':
            while True:
                sym = dec.read(self.freq_table)
                if sym == 256:
                    break
                decoded.append(sym)
                
        elif self.model_type == 'ppm':
            history = []
            while True:
                sym = decode_symbol(self.trained_model, history, dec)
                if sym == 256:
                    break
                decoded.append(sym)
                history.append(sym)
                if len(history) > self.order:
                    history.pop(0)
        
        return bytes(decoded)


# ============================================================
# 测试数据生成器
# ============================================================

def generate_json_strings(count: int, start_id: int = 0) -> List[bytes]:
    """生成 JSON 格式的测试字符串"""
    pattern = '{{"id":"{id:05d}","name":"user_{id:05d}","value":{value},"status":"active"}}'
    strings = []
    for i in range(count):
        id_val = start_id + i
        data = pattern.format(id=id_val, value=id_val * 10 + 100)
        strings.append(data.encode('utf-8'))
    return strings


def generate_log_strings(count: int, start_id: int = 0) -> List[bytes]:
    """生成日志格式的测试字符串"""
    pattern = '2024-01-01 12:00:{sec:02d} [INFO] User {id:05d} logged in from 192.168.1.{ip}'
    strings = []
    for i in range(count):
        id_val = start_id + i
        data = pattern.format(sec=i % 60, id=id_val, ip=(id_val % 254) + 1)
        strings.append(data.encode('utf-8'))
    return strings


def generate_csv_strings(count: int, start_id: int = 0) -> List[bytes]:
    """生成 CSV 格式的测试字符串"""
    strings = []
    for i in range(count):
        id_val = start_id + i
        data = f"{id_val},Product_{id_val % 100},{id_val * 10 + 100},2024-01-01,Active"
        strings.append(data.encode('utf-8'))
    return strings


def generate_xml_strings(count: int, start_id: int = 0) -> List[bytes]:
    """生成 XML 格式的测试字符串"""
    pattern = '<record><id>{id}</id><name>Item_{id}</name><value>{value}</value></record>'
    strings = []
    for i in range(count):
        id_val = start_id + i
        data = pattern.format(id=id_val, value=id_val * 10 + 100)
        strings.append(data.encode('utf-8'))
    return strings


def generate_url_strings(count: int, start_id: int = 0) -> List[bytes]:
    """生成 URL 格式的测试字符串"""
    pattern = 'https://api.example.com/v1/users/{id}/profile?token=abc123&timestamp={ts}'
    strings = []
    for i in range(count):
        id_val = start_id + i
        data = pattern.format(id=id_val, ts=1700000000 + id_val)
        strings.append(data.encode('utf-8'))
    return strings


# ============================================================
# 测试执行器
# ============================================================

def run_single_test(name: str, test_strings: List[bytes], 
                   train_strings: List[bytes], 
                   model_type: str, order: int = 3,
                   verbose: bool = False) -> Dict:
    """
    运行单个压缩测试
    :return: 测试结果字典
    """
    # 1. 训练
    compressor = ShortStringCompressor(model_type, order)
    start_time = time.time()
    compressor.train(train_strings, verbose=verbose)
    train_time = time.time() - start_time
    
    # 2. 压缩测试
    total_orig = 0
    total_comp = 0
    success_count = 0
    
    start_time = time.time()
    for orig_data in test_strings:
        compressed = compressor.compress(orig_data)
        decompressed = compressor.decompress(compressed)
        
        total_orig += len(orig_data)
        total_comp += len(compressed)
        
        if orig_data == decompressed:
            success_count += 1
    
    compress_time = time.time() - start_time
    
    # 3. 统计结果
    avg_orig = total_orig / len(test_strings)
    avg_comp = total_comp / len(test_strings)
    ratio = total_comp / total_orig if total_orig > 0 else 0
    
    return {
        'name': name,
        'model': model_type,
        'order': order,
        'train_count': len(train_strings),
        'test_count': len(test_strings),
        'success_count': success_count,
        'success_rate': success_count / len(test_strings),
        'avg_orig': avg_orig,
        'avg_comp': avg_comp,
        'ratio': ratio,
        'savings': 1 - ratio,
        'train_time': train_time,
        'compress_time': compress_time,
        'avg_time_ms': compress_time / len(test_strings) * 1000
    }


def print_test_result(result: Dict):
    """打印单个测试结果"""
    print(f"\n{'='*70}")
    print(f"测试: {result['name']}")
    print(f"模型: {result['model'].upper()}, 阶数: {result['order'] if result['model'] == 'ppm' else 'N/A'}")
    print(f"{'='*70}")
    print(f"训练: {result['train_count']} 个字符串, 耗时 {result['train_time']:.4f}s")
    print(f"\n结果:")
    print(f"  测试字符串数: {result['test_count']}")
    print(f"  成功率: {result['success_count']}/{result['test_count']} ({result['success_rate']*100:.1f}%)")
    print(f"  平均原始大小: {result['avg_orig']:.1f} 字节")
    print(f"  平均压缩大小: {result['avg_comp']:.1f} 字节")
    print(f"  压缩率: {result['ratio']:.2%}")
    print(f"  节省空间: {result['savings']*100:.1f}%")
    print(f"  压缩耗时: {result['compress_time']:.4f}s")
    print(f"  平均每个: {result['avg_time_ms']:.2f}ms")


def run_test_case(case_name: str, generator_func, train_count: int = 100, 
                 test_count: int = 50, models: List[Tuple[str, int]] = None,
                 show_training_details: bool = False):
    """
    运行一个完整的测试用例（测试所有模型）
    :param case_name: 测试用例名称
    :param generator_func: 数据生成函数
    :param train_count: 训练样本数
    :param test_count: 测试样本数
    :param models: 要测试的模型列表 [(model_type, order), ...]
    :param show_training_details: 是否显示训练详情
    """
    if models is None:
        models = [
            ('simple', 0),
            ('ppm', 1),
            ('ppm', 3),
            ('ppm', 5)
        ]
    
    print(f"\n{'#'*70}")
    print(f"# 测试用例: {case_name}")
    print(f"{'#'*70}")
    
    # 生成数据
    train_data = generator_func(train_count, start_id=0)
    test_data = generator_func(test_count, start_id=train_count)
    
    # 显示示例
    print(f"\n示例数据 (前3个):")
    for i, s in enumerate(test_data[:3]):
        preview = s.decode('utf-8', errors='replace')
        if len(preview) > 80:
            preview = preview[:77] + "..."
        print(f"  [{i}] {preview} ({len(s)} bytes)")
    
    # 测试所有模型
    results = []
    for model_type, order in models:
        model_name = f"{case_name} - {model_type.upper()}"
        if model_type == 'ppm':
            model_name += f" Order {order}"
        
        result = run_single_test(
            model_name, test_data, train_data, 
            model_type, order,
            verbose=show_training_details and model_type == 'simple'  # 只显示0阶的详情
        )
        results.append(result)
        print_test_result(result)
    
    # 总结对比
    print(f"\n{'='*70}")
    print(f"{case_name} - 压缩率对比:")
    print(f"{'='*70}")
    for r in results:
        model_label = f"{r['model'].upper()}-{r['order']}" if r['model'] == 'ppm' else r['model'].upper()
        print(f"  {model_label:<12}: {r['ratio']:>6.2%}  (节省 {r['savings']*100:>5.1f}%)")
    
    return results


# ============================================================
# 主测试程序
# ============================================================

def main():
    print("="*70)
    print("短字符串压缩测试套件")
    print("场景: 大量相似的 ~100 字节字符串")
    print("="*70)
    
    all_results = []
    
    # 测试用例 1: JSON 数据
    results = run_test_case(
        "JSON数据",
        generate_json_strings,
        train_count=100,
        test_count=50,
        show_training_details=True  # 显示第一个测试的训练详情
    )
    all_results.extend(results)
    
    # 测试用例 2: 日志数据
    results = run_test_case(
        "日志数据",
        generate_log_strings,
        train_count=100,
        test_count=50
    )
    all_results.extend(results)
    
    # 测试用例 3: CSV 数据
    results = run_test_case(
        "CSV数据",
        generate_csv_strings,
        train_count=100,
        test_count=50
    )
    all_results.extend(results)
    
    # 测试用例 4: XML 数据
    results = run_test_case(
        "XML数据",
        generate_xml_strings,
        train_count=100,
        test_count=50
    )
    all_results.extend(results)
    
    # 测试用例 5: URL 数据
    results = run_test_case(
        "URL数据",
        generate_url_strings,
        train_count=100,
        test_count=50
    )
    all_results.extend(results)
    
    # 最终总结
    print(f"\n{'#'*70}")
    print(f"# 最终总结")
    print(f"{'#'*70}")
    print(f"\n总测试数: {len(all_results)}")
    print(f"总成功率: {sum(r['success_count'] for r in all_results) / sum(r['test_count'] for r in all_results) * 100:.1f}%")
    
    # 找出最佳压缩配置
    best_result = min(all_results, key=lambda x: x['ratio'])
    print(f"\n最佳压缩配置:")
    print(f"  测试: {best_result['name']}")
    print(f"  压缩率: {best_result['ratio']:.2%} (节省 {best_result['savings']*100:.1f}%)")
    print(f"  平均压缩大小: {best_result['avg_comp']:.1f} 字节")


if __name__ == "__main__":
    main()
