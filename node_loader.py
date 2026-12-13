import importlib.util
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def load(filename: str):
    """按文件名加载 nodes/ 下的代码节点，返回其 main(args) 函数。"""
    spec = importlib.util.spec_from_file_location(
        filename[:-3], os.path.join(ROOT, "nodes", filename)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.main