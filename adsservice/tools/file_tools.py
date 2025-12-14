import pandas as pd
import os

# 获取文件夹路径和指定文件名前缀，获取文件
def get_file_path(file_path, file_name):
    if not os.path.exists(file_path):
        return None

    file_list = os.listdir(file_path)
    for file in file_list:
        if file.startswith(file_name):
            return os.path.join(file_path, file)

    return None

# 列名一样的话则合并
def smart_aggregation(df, group_cols) -> pd.DataFrame:
    numeric_cols = df.columns.drop(group_cols).intersection(df.select_dtypes(include='number').columns.tolist())
    str_cols = df.columns.drop(group_cols).difference(numeric_cols).tolist()

    # 构建聚合规则
    agg_rules = {col: 'sum' for col in numeric_cols}
    for col in str_cols:
        agg_rules[col] = lambda x: ' | '.join(x.dropna().astype(str))

        # 执行分组聚合
    return df.groupby(group_cols, as_index=False).agg(agg_rules)


# 同一文件夹下的指定多张表直接合并(面板数据)
def combine_csv(folder_path, prefix, pre_func=None, after_func=None):
    """
    合并指定文件夹及其子文件夹中符合前缀条件的所有 CSV 文件。

    参数:
        folder_path (str): 主文件夹路径。
        prefix (str): 文件名前缀，用于筛选需要合并的文件。
        pre_func (function): 在合并前对每个 DataFrame 进行预处理的函数（可选）。
        after_func (function): 在合并后对最终 DataFrame 进行后处理的函数（可选）。
    返回:
        pd.DataFrame: 合并后的 DataFrame。
    """
    combine_df = None

    # 遍历主文件夹及其所有子文件夹
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            # 检查文件是否以指定前缀开头且为 CSV 文件
            if file.startswith(prefix) and file.endswith('.csv'):
                file_path = os.path.join(root, file)
                try:
                    # 读取 CSV 文件
                    current_df = pd.read_csv(file_path)

                    # 如果提供了预处理函数，则对当前 DataFrame 进行预处理
                    if pre_func is not None:
                        current_df = pre_func(current_df)

                    # 第一次直接赋值，后续追加
                    if combine_df is None:
                        combine_df = current_df
                    else:
                        combine_df = pd.concat([combine_df, current_df], axis=0, ignore_index=True)

                except Exception as e:
                    print(f"Error processing file {file_path}: {e}")

    # 如果提供了后处理函数，则对合并后的 DataFrame 进行后处理
    if after_func is not None and combine_df is not None:
        combine_df = after_func(combine_df)

    return combine_df


# 获取素材文件夹下的所有文件
def get_files_as_dataframe(base_folder):
    """
    遍历指定文件夹下的所有文件，并返回包含文件名及其所属文件夹路径的 Pandas DataFrame。

    :param base_folder: 指定的根文件夹路径
    :return: Pandas DataFrame，包含文件名和所属文件夹信息
    """
    data = {
        'filename': [],  # 文件名
        'folder_path': [],  # 所属文件夹路径（以斜杠分隔的字符串）
    }

    # 遍历指定文件夹及其子文件夹
    for root, dirs, files in os.walk(base_folder):
        # 计算当前文件夹相对于 base_folder 的相对路径
        relative_folder = os.path.relpath(root, base_folder)

        # 如果相对路径是'.'，说明是根文件夹本身，将其置为空字符串
        if relative_folder == '.':
            relative_folder = ''

        # 遍历当前文件夹下的所有文件
        for file in files:
            # 构造文件夹路径和文件夹列表
            folder_path = '/'.join(filter(None, relative_folder.split(os.sep)))  # 路径字符串
            folders = list(filter(None, relative_folder.split(os.sep)))  # 文件夹列表

            # 去掉后缀
            file = file.split('.')[0]

            # 将数据添加到字典中
            data['filename'].append(file)
            data['folder_path'].append(folder_path)

    # 创建并返回 DataFrame
    return pd.DataFrame(data)