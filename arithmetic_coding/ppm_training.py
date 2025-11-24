
import pickle
from .ppm_model import PpmModel

def train_ppm_model(data: bytes, order: int) -> PpmModel:
    """
    训练 PPM 模型，从给定的数据中学习上下文频率。
    
    :param data: 训练数据（字节序列）
    :param order: PPM 阶数
    :return: 训练好的 PpmModel
    """
    model = PpmModel(order, 258, 257)
    history = []
    
    for b in data:
        # 更新上下文频率
        model.increment_contexts(history, b)
        history.append(b)
        if len(history) > model.order:
            history.pop(0)
    
    return model

def save_ppm_model(model: PpmModel, filepath: str):
    """
    保存训练好的 PPM 模型到文件。
    
    :param model: 要保存的模型
    :param filepath: 保存路径
    """
    with open(filepath, 'wb') as f:
        pickle.dump(model, f)

def load_ppm_model(filepath: str) -> PpmModel:
    """
    从文件加载 PPM 模型。
    
    :param filepath: 模型文件路径
    :return: 加载的 PpmModel
    """
    with open(filepath, 'rb') as f:
        return pickle.load(f)
