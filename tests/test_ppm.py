
import unittest
import io
import os
import random
import sys
import subprocess
import time

# Add project root to sys.path to allow running this script directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arithmetic_coding.bit_io import BitOutputStream, BitInputStream
from arithmetic_coding.ppm_model import PpmModel
from arithmetic_coding.arithmetic_coder import ArithmeticEncoder, ArithmeticDecoder
from arithmetic_coding.main import encode_symbol, decode_symbol

def safe_remove(filepath: str, max_retries: int = 5, delay: float = 0.2) -> None:
    """
    安全删除文件,带重试机制以处理 Windows 文件锁定问题
    
    Args:
        filepath: 要删除的文件路径
        max_retries: 最大重试次数
        delay: 每次重试之间的延迟(秒)
    """
    for attempt in range(max_retries):
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
            return  # 删除成功,直接返回
        except (OSError, PermissionError) as e:
            if attempt < max_retries - 1:
                time.sleep(delay)  # 等待后重试
            else:
                # 最后一次尝试失败,打印警告但不抛出异常
                print(f"警告: 无法删除文件 {filepath}: {e}")


class TestPPM(unittest.TestCase):
    def test_ppm_round_trip(self):
        # Test PPM with a small string
        data = b"hello world hello world"
        buf = io.BytesIO()
        out = BitOutputStream(buf)
        enc = ArithmeticEncoder(32, out)
        
        # Order 1 PPM
        model = PpmModel(1, 258, 257)
        history = []
        
        for b in data:
            encode_symbol(model, history, b, enc)
            model.increment_contexts(history, b)
            history.append(b)
            if len(history) > model.order:
                history.pop(0)
        
        encode_symbol(model, history, 256, enc) # EOF
        enc.finish()
        out.close()
        
        # Decode
        buf.seek(0)
        inp = BitInputStream(buf)
        dec = ArithmeticDecoder(32, inp)
        model = PpmModel(1, 258, 257)
        history = []
        
        decoded = bytearray()
        while True:
            sym = decode_symbol(model, history, dec)
            if sym == 256:
                break
            decoded.append(sym)
            model.increment_contexts(history, sym)
            history.append(sym)
            if len(history) > model.order:
                history.pop(0)
                
        self.assertEqual(data, decoded)

class TestEndToEnd(unittest.TestCase):
    def test_file_compression(self):
        # Create a random file
        filename = "test_data.bin"
        with open(filename, "wb") as f:
            f.write(os.urandom(1024))
            
        # Compress - 使用 subprocess.run 确保进程完全退出
        subprocess.run([sys.executable, "-m", "arithmetic_coding.main", "encode", 
                       "--input", "test_data.bin", "test_data.enc", "--model", "simple"], 
                      check=True)
        
        # Decompress
        subprocess.run([sys.executable, "-m", "arithmetic_coding.main", "decode", 
                       "test_data.enc", "test_data.dec", "--model", "simple"], 
                      check=True)
        
        # Verify
        with open(filename, "rb") as f1, open("test_data.dec", "rb") as f2:
            self.assertEqual(f1.read(), f2.read())
            
        # Clean up - 使用 safe_remove 处理文件锁定
        safe_remove(filename)
        safe_remove("test_data.enc")
        safe_remove("test_data.dec")

    def test_ppm_file_compression(self):
        # Create a text file (PPM works better on text)
        filename = "test_text.txt"
        with open(filename, "wb") as f:
            f.write(b"hello world " * 100)
            
        # Compress - 使用 subprocess.run 确保进程完全退出
        subprocess.run([sys.executable, "-m", "arithmetic_coding.main", "encode", 
                       "--input", "test_text.txt", "test_text.enc", 
                       "--model", "ppm", "--order", "2"], 
                      check=True)
        
        # Decompress
        subprocess.run([sys.executable, "-m", "arithmetic_coding.main", "decode", 
                       "test_text.enc", "test_text.dec", 
                       "--model", "ppm", "--order", "2"], 
                      check=True)
        
        # Verify
        with open(filename, "rb") as f1, open("test_text.dec", "rb") as f2:
            self.assertEqual(f1.read(), f2.read())
            
        # Clean up - 使用 safe_remove 处理文件锁定
        safe_remove(filename)
        safe_remove("test_text.enc")
        safe_remove("test_text.dec")

    def test_compression_ratio(self):
        # 压缩率测试 (Compression Ratio Test)
        # 使用重复文本测试压缩效果
        data = b"A" * 10000
        filename = "test_ratio.txt"
        with open(filename, "wb") as f:
            f.write(data)
            
        # 使用 PPM 模型压缩 (Order 0 应该就能很好地压缩重复字符)
        # 这里使用 Order 1 演示
        subprocess.run([sys.executable, "-m", "arithmetic_coding.main", "encode", 
                       "--input", "test_ratio.txt", "test_ratio.enc", 
                       "--model", "ppm", "--order", "1"], 
                      check=True)
        
        orig_size = os.path.getsize(filename)
        comp_size = os.path.getsize("test_ratio.enc")
        
        # 验证压缩率
        ratio = comp_size / orig_size
        print(f"Original: {orig_size}, Compressed: {comp_size}, Ratio: {ratio:.4f}")
        
        # 重复字符应该有极高的压缩率,期望压缩后大小小于原始大小的 1% (加上头文件开销可能略高,但肯定很小)
        self.assertLess(ratio, 0.01, "压缩率未达到预期 (Should be < 1%)")
        
        # 清理 - 使用 safe_remove 处理文件锁定
        safe_remove(filename)
        safe_remove("test_ratio.enc")

if __name__ == '__main__':
    unittest.main()
