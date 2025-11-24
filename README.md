# Arithmetic Coding - 算术编码实现

专为**大量相似短字符串**（~100字节）压缩优化的算术编码库。

## 核心特性

- ✅ **0阶模型**：基于字符频率的静态压缩
- ✅ **多阶PPM模型**：基于上下文的自适应压缩
- ✅ **预训练模型**：支持外部训练和模型重用
- ✅ **全字节支持**：处理0-255所有字节值

## 快速开始

### 安装依赖

无需额外依赖，仅需 Python 3.10+

### 运行测试

```bash
# 运行主测试套件（推荐）
python -m pytest tests/test_compression.py -v

# 或直接运行
python tests/test_compression.py
```

### 使用示例

```python
from arithmetic_coding.ppm_training import train_ppm_model
from tests.test_compression import ShortStringCompressor

# 1. 准备训练数据
training_data = [
    b'{"id":"001","value":100}',
    b'{"id":"002","value":200}',
    # ... 更多相似数据
]

# 2. 创建并训练压缩器
compressor = ShortStringCompressor(model_type='ppm', order=3)
compressor.train(training_data)

# 3. 压缩新数据
test_data = b'{"id":"999","value":999}'
compressed = compressor.compress(test_data)
print(f"原始: {len(test_data)} 字节 -> 压缩: {len(compressed)} 字节")

# 4. 解压
├── arithmetic_coder.py    # 编码器/解码器
├── frequency_table.py     # 0阶频率表
├── ppm_model.py           # 多阶PPM模型
└── ppm_training.py        # 模型训练工具

tests/
├── test_compression.py    # 主测试套件（推荐）
├── test_basic.py          # 基础单元测试
└── test_ppm.py            # PPM专项测试
```

## 参考

本实现参考了 [Nayuki's Reference Arithmetic Coding](https://github.com/nayuki/Reference-arithmetic-coding)
