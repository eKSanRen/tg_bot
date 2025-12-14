import os

import pandas as pd
import re
from const import *
from .ads_time import *
from .path_tools import *

def calculate_last_column_sum(df, index):
	"""
	计算 DataFrame 指定列的总和，遇到中文或 "N/A" 则当作 0。

	参数:
		df (pandas.DataFrame): 输入的 DataFrame。
		index (int): 列的索引，-1 表示最后一列。

	返回:
		float: 指定列的总和。
	"""
	if df.empty:
		return 0

	# 获取指定列的列名
	target_column = df.columns[index]

	# 处理收益数据，去除 "IDR" 和逗号，并转换为数值
	df[target_column] = df[target_column].astype(str).replace({'N/A': '0', '': '0'})
	df[target_column] = df[target_column].apply(lambda x: re.sub(r'[IDR\s,]', '', x))  # 去掉 "IDR" 和逗号
	df[target_column] = pd.to_numeric(df[target_column], errors='coerce')  # 转换为数值类型

	# 将 NaN 视为 0
	df[target_column].fillna(0, inplace=True)

	# 计算总和
	total = df[target_column].sum()

	return total

# 日报的汇总
def summarize_past_x_days(sum_path, last_days):
	if not os.path.exists(sum_path):
		return None

	df = pd.read_csv(sum_path)

	# 确保时间列是 datetime 类型
	df['时间'] = pd.to_datetime(df['时间'])

	# 获取当前时间（假设是 DataFrame 中最后的时间）
	current_time = df['时间'].max()

	# 计算 X 天前的时间
	past_time = current_time - pd.Timedelta(days=last_days)

	# 筛选出过去 X 天的数据
	past_x_days_data = df[df['时间'] >= past_time]

	# 计算总和, [总消耗][总注册][新增][新增首次充值]
	sum = past_x_days_data[['总消耗', '总注册', '新增', '新增首次充值']].sum()
	# 计算 C 列的均值
	# mean_c = past_x_days_data['C'].mean()
	# sum_df = sum.to_frame()
	sum['付费率'] = sum['新增'] / sum['总注册']
	sum['新增首日ROAS'] = sum['新增首次充值'] / sum['总消耗']

	# 返回结果
	return sum

# FB数据汇总
def summarize_delivery_by_columns(delivery_df, main_columns):
	# 转换为数值类型，无法转换的内容变为 NaN
	delivery_df[FB_COLUMNS_CAMP_BUDGET] = pd.to_numeric(delivery_df[FB_COLUMNS_CAMP_BUDGET], errors='coerce')

	# 过滤掉 NaN 值，并将列转换为整数类型
	delivery_df = delivery_df.dropna(subset=[FB_COLUMNS_CAMP_BUDGET])
	delivery_df[FB_COLUMNS_CAMP_BUDGET] = delivery_df[FB_COLUMNS_CAMP_BUDGET].astype(int)

	summary_df = (
		delivery_df
		.groupby(main_columns, as_index=False)
		.agg({
			FB_COLUMNS_SPENT: 'sum',
			FB_COLUMNS_LINK_CLICKS: 'sum',
			FB_COLUMNS_REG: 'sum',
			FB_COLUMNS_SUB: 'sum',
			FB_COLUMNS_PURCHASE: 'sum',
			FB_COLUMNS_CAMP_BUDGET: 'mean',
			FB_LAST_DAYS: 'mean',
		})
	)

	summary_df = summary_df.applymap(lambda x: round(x, 2) if isinstance(x, (int, float)) else x)
	return summary_df

# 关联组配置, 获取关键配置的信息
def sum_delivery_by_set_config(delivery_df, set_config_path):
	set_df = pd.read_csv(set_config_path)
	result = pd.merge(delivery_df, set_df, left_on=FB_COLUMNS_SET_NAME, right_on='ID', how='left')

	grouped_df = (
		result.groupby([SET_COLUMNS_LAL, SET_AGE, SET_CONVERSION_EVENT, AD_TAG])
		.agg(
			FB_COLUMNS_SPENT_sum=(FB_COLUMNS_SPENT, 'sum'),
			FB_COLUMNS_LINK_CLICKS_sum=(FB_COLUMNS_LINK_CLICKS, 'sum'),
			FB_COLUMNS_REG_sum=(FB_COLUMNS_REG, 'sum'),
			FB_COLUMNS_SUB_sum=(FB_COLUMNS_SUB, 'sum'),
			IMG_list=(  # 新增列：将 'IMG' 列的值聚合为列表
				FB_COLUMNS_AD_NAME,
				lambda x: x.tolist()  # 将分组内的 'IMG' 值转换为列表
			)
		)
		.reset_index()
	)

	grouped_df[FB_CVR] = grouped_df['FB_COLUMNS_REG_sum'] / grouped_df['FB_COLUMNS_LINK_CLICKS_sum']
	grouped_df[FB_COLUMNS_COST_REG] = grouped_df['FB_COLUMNS_SPENT_sum'] / grouped_df['FB_COLUMNS_REG_sum']
	grouped_df[FB_COLUMNS_COST_SUB] = grouped_df['FB_COLUMNS_SPENT_sum'] / grouped_df['FB_COLUMNS_SUB_sum']

	return grouped_df

# 通过组ID和素材命名, 查找过去两天的数据
def find_row_by_set_id_and_ad_name(agent_code, channel_code, set_id, ad_name):
	last_date = get_last_date_time(d=1)
	last_2_date = get_last_date_time(d=2)


def extract_and_calculate_days(series_name):
	"""
	从单个系列名称中提取时间格式部分，并计算到当前日期的天数差。

	:param series_name: 系列名称（字符串）
	:return: 持续投放天数（整数），如果无效则返回 None
	"""
	# 获取当前日期
	current_date = datetime.now()

	# 提取时间格式部分（如 '030801' 或 '022601'）
	time_part = series_name.split("_")[3]  # 假设时间部分始终在第4个下划线分割的部分
	if len(time_part) >= 4:
		date_str = time_part[:4]  # 取前4位（如 '0308' 或 '0226'）
		try:
			# 将时间格式转换为日期对象（假设年份为当前年份）
			extracted_date = datetime.strptime(f"{current_date.year}{date_str}", "%Y%m%d")

			# 计算天数差
			days_diff = (current_date - extracted_date).days

			return days_diff
		except ValueError:
			# 如果日期格式不正确，返回 None
			return 99
	else:
		return 99  # 如果长度不足6位，返回 None


def extract_and_calculate_running_days(create_date_str):
	"""
    支持多种日期格式的天数计算。
    """
	date_formats = ["%Y/%m/%d", "%Y-%m-%d"]
	for date_format in date_formats:
		try:
			create_date = datetime.strptime(create_date_str, date_format)
			today = datetime.today()

			if create_date > today:
				return 0

			return (today - create_date).days
		except ValueError:
			continue

	# 如果所有格式都失败，返回 None
	print(f"无法解析日期: {create_date_str}")
	return 0


def expand_campaign_and_adset_data(delivery_sum_df, last_delivery, first_charge):
	# 添加日期列（假设 delivery_sum_df 是今天数据，last_delivery 包含过去5天数据）
	# delivery_sum_df[FB_COLUMNS_START_DATE] = pd.Timestamp.today().date()  # 今天日期
	# 假设 last_delivery 已有 'date' 列记录历史日期，若没有需先处理

	agg_config = {
		# 列名保持为 FB_COLUMNS_SPENT 的实际值（例如 "广告花费"）
		FB_COLUMNS_SPENT: (FB_COLUMNS_SPENT, "sum"),
		FB_COLUMNS_REG: (FB_COLUMNS_REG, "sum"),
		first_charge: (first_charge, "sum"),
		FB_COLUMNS_IMPRESSION: (FB_COLUMNS_IMPRESSION, "sum"),
		FB_COLUMNS_LINK_CLICKS: (FB_COLUMNS_LINK_CLICKS, "sum"),
		FB_COLUMNS_CAMP_BUDGET: (FB_COLUMNS_CAMP_BUDGET, "mean"),
	}

	# 合并数据
	combined_df = pd.concat([delivery_sum_df, last_delivery], ignore_index=True)

	# --------------------------
	# 1. 系列（Campaign）每日数据展开
	# --------------------------
	campaign_daily = (
		combined_df.groupby(
			[FB_COLUMNS_CAMP_NAME, FB_COLUMNS_START_DATE],
			as_index=False
		)
		.agg(**agg_config)  # 使用动态生成的聚合操作
		.sort_values(by=[FB_COLUMNS_CAMP_NAME, FB_COLUMNS_START_DATE], ascending=[False, True])
		.reset_index(drop=True)
	)

	# --------------------------
	# 2. 组（Ad Set）每日数据展开
	# --------------------------
	adset_daily = (
		combined_df.groupby(
		[FB_COLUMNS_SET_ID, FB_COLUMNS_SET_NAME, FB_COLUMNS_CAMP_NAME, FB_COLUMNS_START_DATE],
		as_index=False
		)
		.agg(**agg_config)
		.sort_values(by=[FB_COLUMNS_SET_ID, FB_COLUMNS_START_DATE], ascending=[False, True])
		.reset_index(drop=True)
	)

	# 统一日期格式


	return campaign_daily, adset_daily


def expand_ad_data(delivery_sum_df, last_delivery, first_charge, is_split_date=True, after_func=None):
	"""
	获取素材的日报时序数据
	:param delivery_sum_df:
	:param last_delivery:
	:param first_charge:
	:param is_split_date: 是汇总还是日期时序数据
	:param after_func:
	:return:
	"""
	# 添加日期列（假设 delivery_sum_df 是今天数据，last_delivery 包含过去5天数据）
	# delivery_sum_df[FB_COLUMNS_START_DATE] = pd.Timestamp.today().date() # 今天日期
	# 假设 last_delivery 已有 'date' 列记录历史日期，若没有需先处理

	group_columns = [FB_COLUMNS_AD_NAME]
	assend = [False]
	if is_split_date:
		group_columns = [FB_COLUMNS_AD_NAME, FB_COLUMNS_START_DATE]
		assend = [False, True]

	agg_config = {
		# 列名保持为 FB_COLUMNS_SPENT 的实际值（例如 "广告花费"）
		FB_COLUMNS_SPENT: (FB_COLUMNS_SPENT, "sum"),
		FB_COLUMNS_REG: (FB_COLUMNS_REG, "sum"),
		FB_FIRST_CHARGE: (first_charge, "sum"),
		FB_COLUMNS_IMPRESSION: (FB_COLUMNS_IMPRESSION, "sum"),
		FB_COLUMNS_LINK_CLICKS: (FB_COLUMNS_LINK_CLICKS, "sum"),
	}

	# 合并数据
	combined_df = pd.concat([delivery_sum_df, last_delivery], ignore_index=True)

	# --------------------------
	# 1. 系列（Campaign）每日数据展开
	# --------------------------
	ad_daily = (
		combined_df.groupby(
		group_columns,
		as_index=False
		)
		.agg(**agg_config) # 使用动态生成的聚合操作
		.sort_values(by=group_columns, ascending=assend)
		.reset_index(drop=True)
	)

	# 新增列：获取每条广告最新一天的消耗
	latest_spent = (
		combined_df.groupby(FB_COLUMNS_AD_NAME)
		.apply(
			lambda x: x.loc[x[FB_COLUMNS_START_DATE].idxmax(), FB_COLUMNS_SPENT]
			if not x.empty
			else 0
		)
		.reset_index(name=FB_LATEST_DAY_SPENT)
	)

	# 将最新一天的总消耗合并回原数据
	ad_daily = ad_daily.merge(latest_spent, on=FB_COLUMNS_AD_NAME, how="left")

	if after_func is not None:
		ad_daily = after_func(ad_daily)

	return ad_daily


def expand_ad_data_global(delivery_sum_df, last_delivery, first_charge, is_split_date=True, after_func=None):
	"""
	获取素材的日报时序数据
	:param delivery_sum_df:
	:param last_delivery:
	:param first_charge:
	:param is_split_date: 是汇总还是日期时序数据
	:param after_func:
	:return:
	"""
	# 添加日期列（假设 delivery_sum_df 是今天数据，last_delivery 包含过去5天数据）
	# delivery_sum_df[FB_COLUMNS_START_DATE] = pd.Timestamp.today().date() # 今天日期
	# 假设 last_delivery 已有 'date' 列记录历史日期，若没有需先处理

	group_columns = [FB_COLUMNS_AD_NAME]
	assend = [False]
	if is_split_date:
		group_columns = [FB_COLUMNS_AD_NAME, FB_COLUMNS_START_DATE]
		assend = [False, True]

	agg_config = {
		# 列名保持为 FB_COLUMNS_SPENT 的实际值（例如 "广告花费"）
		FB_COLUMNS_SPENT: (FB_COLUMNS_SPENT, "sum"),
		FB_COLUMNS_REG: (FB_COLUMNS_REG, "sum"),
		FB_FIRST_CHARGE: (first_charge, "sum"),
		FB_COLUMNS_IMPRESSION: (FB_COLUMNS_IMPRESSION, "sum"),
		FB_COLUMNS_LINK_CLICKS: (FB_COLUMNS_LINK_CLICKS, "sum"),
		FB_LATEST_DAY_SPENT: (FB_LATEST_DAY_SPENT, "sum"),
	}

	# 合并数据
	combined_df = pd.concat([delivery_sum_df, last_delivery], ignore_index=True)

	# --------------------------
	# 1. 系列（Campaign）每日数据展开
	# --------------------------
	ad_daily = (
		combined_df.groupby(
		group_columns,
		as_index=False
		)
		.agg(**agg_config) # 使用动态生成的聚合操作
		.sort_values(by=group_columns, ascending=assend)
		.reset_index(drop=True)
	)

	if after_func is not None:
		ad_daily = after_func(ad_daily)

	return ad_daily

def calculate_deviation_from_campaign_average(df, campaign_id_col, ad_set_id_col, metrics):
	"""
	计算每个广告组的多指标数据距离其所属系列的平均值的偏差值。

	Args:
		df (pd.DataFrame): 包含投放数据的 DataFrame。
		campaign_id_col (str): 广告系列 ID 的列名。
		ad_set_id_col (str): 广告组 ID 的列名。
		metrics (list): 需要计算偏差值的指标列名列表 (例如 ['CPI', 'CPP']).

	Returns:
		pd.DataFrame: 包含原始数据以及每个指标相对于系列平均值的偏差百分比的 DataFrame。
	"""
	if df.empty:
		print("错误：输入的 DataFrame 为空。")
		return df

	if campaign_id_col not in df.columns or ad_set_id_col not in df.columns:
		print("错误：指定的广告系列 ID 或广告组 ID 列名不存在于 DataFrame 中。")
		return df

	# 用于存储偏差列的名称
	deviation_columns = []
	for metric in metrics:
		if metric not in df.columns:
			print(f"警告：指标列 '{metric}' 不存在于 DataFrame 中，将跳过。")
			continue

		# 计算每个系列的平均指标值
		campaign_avg = df.groupby(campaign_id_col)[metric].mean().reset_index()
		campaign_avg = campaign_avg.rename(columns={metric: f'Avg_{metric}_Campaign'})

		# 将系列平均值合并回原始 DataFrame
		df = pd.merge(df, campaign_avg, on=campaign_id_col, how='left')

		# 计算每个广告组相对于系列平均值的偏差百分比
		deviation_col_name = f'{metric}_Deviation_From_Campaign'
		df[deviation_col_name] = ((df[metric] - df[f'Avg_{metric}_Campaign']) / df[f'Avg_{metric}_Campaign']) * 100
		deviation_columns.append(deviation_col_name)  # 将偏差列名添加到列表中

		# 删除临时平均值列，如果需要可以保留
		df.drop(columns=[f'Avg_{metric}_Campaign'], inplace=True)

	# 计算所有偏差列的总和
	if deviation_columns:
		df['Total_Deviation_From_Campaign'] = df[deviation_columns].sum(axis=1)
	else:
		df['Total_Deviation_From_Campaign'] = 0.0  # 如果没有计算出任何偏差列，则总和为 0

	return df

def round_numerical_columns(df, decimals=3):
	"""
	将 Pandas DataFrame 中所有数值列的值保留指定小数位数。

	Args:
	df: Pandas DataFrame 对象。
	decimals: int, 要保留的小数位数，默认为 3。

	Returns:
	Pandas DataFrame 对象，所有数值列已按指定小数位数四舍五入。
	"""
	# 复制 DataFrame，以免修改原始数据
	df_rounded = df.copy()

	# 遍历 DataFrame 的所有列
	for col in df_rounded.columns:
		# 检查列的数据类型是否为数值类型
		if pd.api.types.is_numeric_dtype(df_rounded[col]):
			# 对数值列应用 round() 方法
			df_rounded[col] = df_rounded[col].round(decimals)

	return df_rounded

import numpy as np
def count_cum_rate(concatenated_df, filter_columns, day='', save_columns = []):
	"""
	计算时序数据的各个指标增速, 并对比分类
	"""
	def simple_judge_ad(ad_filter_df):
		"""
		各个指标的增速对比分类
		"""
		df = ad_filter_df

		conditions = [
			(df['cum_rate_spent'] > df['cum_rate_reg']) & (df['cum_rate_spent'] > df['cum_rate_purchase']),
			# 条件1：a > b 且 a > c
			(df['cum_rate_spent'] > df['cum_rate_reg']) ^ (df['cum_rate_spent'] > df['cum_rate_purchase']),
			# 条件2：a > b 或 a > c（但不是同时）
			(df['cum_rate_spent'] == df['cum_rate_reg']) & (df['cum_rate_spent'] == df['cum_rate_purchase']),
			(df['cum_rate_spent'] <= df['cum_rate_reg']) & (df['cum_rate_spent'] < df['cum_rate_purchase'])
			# 条件3：a <= b 且 a < c
		]

		values = [0, 1, 1, 2]

		ad_filter_df['rate_grade'] = np.select(conditions, values)
		return ad_filter_df

	print('*************')
	# 预处理
	concatenated_df[FB_COLUMNS_PURCHASE] = concatenated_df[FB_COLUMNS_PURCHASE].fillna(0)
	# 计算当天指标
	concatenated_df['today_reg'] = (concatenated_df[FB_COLUMNS_SPENT] / concatenated_df[FB_COLUMNS_REG]).fillna(0)
	concatenated_df['today_purchase'] = (concatenated_df[FB_COLUMNS_SPENT] / concatenated_df[FB_COLUMNS_PURCHASE]).fillna(0)
	# 新增增速(cum, 将历史算作总和)
	concatenated_df['cum_spent'] = concatenated_df[FB_COLUMNS_SPENT].cumsum()
	concatenated_df['cum_reg'] = concatenated_df[FB_COLUMNS_REG].cumsum()
	concatenated_df['cum_purchase'] = concatenated_df[FB_COLUMNS_PURCHASE].cumsum()
	concatenated_df['cum_cost_reg'] = (concatenated_df['cum_spent'] / concatenated_df['cum_reg']).fillna(0)
	concatenated_df['cum_cost_purchase'] = (concatenated_df['cum_spent'] / concatenated_df['cum_purchase']).fillna(0)
	concatenated_df['cum_rate_spent'] = (concatenated_df['cum_spent'] / concatenated_df['cum_spent'].shift(1)).fillna(1)
	concatenated_df['cum_rate_reg'] = (concatenated_df['cum_reg'] / concatenated_df['cum_reg'].shift(1)).fillna(1)
	concatenated_df['cum_rate_purchase'] = (
				concatenated_df['cum_purchase'] / concatenated_df['cum_purchase'].shift(1)).fillna(1)
	print(f'concatenated_df: {concatenated_df}')

	filter_columns = filter_columns + save_columns + ["today_reg", "today_purchase", "cum_spent", "cum_reg", "cum_purchase", "cum_cost_reg", "cum_cost_purchase",
		 "cum_rate_spent", "cum_rate_reg", "cum_rate_purchase"]
	filter_df = concatenated_df[filter_columns]
	print(f'filter_df: {filter_df}')
	# 信号判断
	final_df = simple_judge_ad(filter_df)
	print(f'final_df: {final_df}')
	print('*************')
	return final_df

def calculate_ema_with_pandas(data, period):
    """
    使用 pandas 库计算 EMA。
		SMA=(N-周期总和)÷N
		加权乘数（或平滑常数）=2÷（时间段+ 1）
		EMA =（收盘价-前一天的EMA）x加权乘数+前一天的EMA

    Args:
        data (list or array-like): 输入的数值列表。
        period (int): EMA 的周期（N）。

    Returns:
        pandas.Series: 包含 EMA 值的 Series。
    """
    if not data:
        return pd.Series([])

    if period <= 0:
        raise ValueError("EMA 周期必须大于 0。")

    s = pd.Series(data)
    # adjust=False 是为了和大多数图表工具计算方法一致
    # com=period-1 是因为 pandas 的 span 参数 = 2/(alpha) - 1，而我们公式中的 N = span
    # 所以 N = 2/alpha - 1 => alpha = 2/(N+1)
    # com = N-1 (com是平滑因子 alpha = 1/(1+com))
    # 这里的 period 参数，pandas 内部会将其转换为 `span` 参数，然后 `span` 再转换为 `alpha`。
    # 关系是 `alpha = 2 / (span + 1)`。
    # 如果我们想让 `alpha` 对应 `2 / (period + 1)`，那么 `span` 就应该等于 `period`。
    # 所以直接使用 span=period 即可
    ema_series = s.ewm(span=period, adjust=False).mean()
    return ema_series