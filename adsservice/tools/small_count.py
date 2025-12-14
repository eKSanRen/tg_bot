import pandas as pd
import numpy as np

def round_to_nearest_multiple_of_50(num):
    """
    将数字取整到最接近的能被 50 整除的数。
    如果正好在两个倍数的中间，则向上取整到更大的倍数。

    参数:
        num (int or float): 输入的数字

    返回:
        int: 取整后的结果
    """
    if pd.isna(num):  # 检查是否为 NaN
        return 0  # 或者其他合理的默认值

    # 计算离输入数字最近的 50 的倍数
    lower = (num // 50) * 50  # 向下取整到最近的 50 的倍数
    upper = lower + 50  # 向上取整到最近的 50 的倍数

    # 判断哪个倍数更接近输入数字
    if num - lower < upper - num:
        return int(lower)
    else:
        return int(upper)

# dataframe所有数字保留两位小数
def df_round(df, num=2):
    df_rounded = df.round(2)
    return df_rounded


# 判断连续一组连续数字趋势
def calculate_trend(df, column_name, scale_min=-10, scale_max=10):
    """
    计算指定列的趋势值，并返回一个量化值（-10 到 10 的区间）。

    :param df: 输入的 DataFrame
    :param column_name: 要分析的列名
    :param scale_min: 趋势值的最小值（默认 -10）
    :param scale_max: 趋势值的最大值（默认 10）
    :return: 趋势量化值
    """
    # 检查列是否存在
    if column_name not in df.columns:
        raise ValueError(f"Column '{column_name}' not found in DataFrame.")

    # 提取目标列
    values = df[column_name]

    # 计算差分
    diffs = values.diff().dropna()

    # 如果差分为空（数据不足两行），返回 0
    if diffs.empty:
        return 0

    # 计算差分的均值和标准差
    mean_diff = diffs.mean()
    std_diff = diffs.std()

    # 防止除零错误
    if std_diff == 0:
        std_diff = 1e-6

    # 标准化差分值到 [-1, 1] 区间
    normalized_trend = mean_diff / std_diff

    # 将标准化值缩放到 [scale_min, scale_max] 区间
    trend_value = np.clip(normalized_trend, -1, 1) * (scale_max - scale_min) / 2 + (scale_max + scale_min) / 2

    return round(trend_value, 2)

def weighted_random_sample(df, weight_column, id_column, count):
    """
    根据指定列的权重进行随机抽样，返回指定数量的 id 列表。

    参数：
    - df: 输入的 DataFrame
    - weight_column: 用于权重的列名
    - id_column: 需要返回的 id 列名
    - count: 返回的数量

    返回：
    - 一个包含抽样结果的 id 列表
    """
    # 检查输入参数是否有效
    if weight_column not in df.columns:
        raise ValueError(f"列 '{weight_column}' 不在 DataFrame 中")
    if id_column not in df.columns:
        raise ValueError(f"列 '{id_column}' 不在 DataFrame 中")
    if count > len(df):
        raise ValueError("请求的数量不能超过 DataFrame 的行数")

    # 确保权重列的值为非负数
    if (df[weight_column] < 0).any():
        raise ValueError(f"权重列 '{weight_column}' 中存在负值")

    # 如果权重列中有零值，可以考虑填充为一个小的正值（如 1e-6）以避免概率为零
    weights = df[weight_column].replace(0, 1e-6)

    # 归一化权重
    normalized_weights = weights / weights.sum()

    # 根据权重随机抽样
    sampled_indices = np.random.choice(
        df.index,
        size=count,
        replace=False,  # 不允许重复抽样
        p=normalized_weights
    )

    # 返回对应的 id 列表
    return df.loc[sampled_indices, id_column].tolist()
