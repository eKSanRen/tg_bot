import os, sys, importlib

def dynamic_import_and_call(dir_name, strategy_name, function_name, *args, **kwargs):
    """
    动态调用指定路径下的模块和函数。
    :param dir_name: 文件夹名（如 "strategy/micro_adjust"）
    :param strategy_name: 策略名称（如 "simple"）
    :param function_name: 要调用的函数名称（如 "hourly_check"）
    :param args: 传递给函数的非关键字参数
    :param kwargs: 传递给函数的关键字参数
    :return: 函数返回的结果
    """
    # 获取当前脚本所在的目录
    current_dir = os.path.dirname(os.path.abspath(__file__))

    # 获取项目根目录
    project_root = os.path.abspath(os.path.join(current_dir, '..'))

    # 构造 micro_adjust 文件夹的绝对路径
    set_handle_dir = os.path.join(project_root, dir_name.replace('/', os.sep))

    # 打印路径以调试
    print(f"Checking directory: {set_handle_dir}")

    # 检查 micro_adjust 文件夹是否存在
    if not os.path.exists(set_handle_dir):
        raise FileNotFoundError(f"Directory '{dir_name}' not found at {set_handle_dir}")

    # 动态添加项目根目录到 sys.path
    if project_root not in sys.path:
        sys.path.append(project_root)

    try:
        # 将路径分隔符转换为模块名格式
        module_name = f"{dir_name.replace(os.sep, '.')}.{strategy_name}"

        # 清除模块缓存（避免重复加载问题）
        if module_name in sys.modules:
            del sys.modules[module_name]

        # 动态导入模块
        module = importlib.import_module(module_name)

        # 检查函数是否存在
        if not hasattr(module, function_name):
            raise AttributeError(f"Module '{module_name}' has no function named '{function_name}'")

        # 获取函数并调用
        function = getattr(module, function_name)
        result = function(*args, **kwargs)
        return result

    except Exception as e:
        # 捕获并打印异常信息
        print(f"Error occurred: {e}")
        raise

    finally:
        # 清理路径（可选）
        if project_root in sys.path:
            sys.path.remove(project_root)