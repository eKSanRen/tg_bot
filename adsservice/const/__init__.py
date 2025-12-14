from .event_const import *
from .strat_const import *
from .rank_const import *
from .pkg_const import *
from .cmd_const import *
from .cmd_const import *
from .kpi_const import *

### 常量定义

# 时区
TIMEZONE_UTC = 'UTC'
TIMEZONE_INDIA = 'Asia/Kolkata'

LEVEL_GAME_PLATFORM = "game"    # 游戏平台
LEVEL_AGENT_LINE = 'agent'      # 代理线
LEVEL_ACCOUNT = 'account'
LEVEL_CAMPAIGN = 'campaign'
LEVEL_AD_SET = 'adset'
LEVEL_AD = 'ad'

# 配置相关
SET_TARGET = '成效目标'
SET_CONVERSION_EVENT = '转化事件'
SET_AGE = '年龄区间'
SET_SEX = '性别'
SET_ANDROID_VERSION = '安卓版本区间'
SET_COLUMNS_LAL = '类似受众'
SET_COLUMNS_EXCLUDE = '排除受众'
AD_TAG = '素材标签'
AD_EFFECT_TAG = '成效标签'

# 决策相关
FB_CTR = 'CTR'  # 链接点击率
FB_CVR = 'CVR'  # 点击注册转化率
FB_PUR = 'PUR'  # 付费率
FB_CPM = 'CPM'  # 千展费用
FB_COST_LINK_CLICK = 'cost per link click'
FB_COLUMNS_NEW_BUDGET = 'new budget'
FB_COLUMNS_CUR_BUDGET = 'cur budget'
FB_LAST_DAYS = 'last days' # 投放天数 (根据命名定)
FB_FIRST_CHARGE = 'first charge' # 首充数量 - 全局统计用到的
FB_FIRST_CHARGE_COST = 'first charge cost' # 首充成本 - 全局统计用到的
FB_LATEST_DAY_SPENT = 'latest day spent'
FB_RUNNING_DAYS = 'running days' # 持续投放天数(从创建天数开始)

# fb报表字段名
FB_COLUMNS_ACCOUNT_NAME = 'Account name'
FB_COLUMNS_CAMP_NAME = 'Campaign name'
FB_COLUMNS_CAMP_ID = 'Campaign ID'
FB_COLUMNS_SET_NAME = 'Ad Set Name'
FB_COLUMNS_SET_ID = 'Ad set ID'
FB_COLUMNS_AD_NAME = 'Ad name'
FB_COLUMNS_AD_ID = 'Ad ID'
FB_COLUMNS_REACH = 'Reach'
FB_COLUMNS_IMPRESSION = 'Impressions'
FB_COLUMNS_FREQUENCY = 'Frequency'
FB_COLUMNS_SPENT = 'Amount spent (USD)'
FB_COLUMNS_LINK_CLICKS = 'Link clicks'
FB_COLUMNS_REG = 'Registrations Completed'
FB_COLUMNS_COST_REG = 'Cost per registration completed'
FB_COLUMNS_SUB = 'Subscriptions'
FB_COLUMNS_SUB_VALUE = 'Subscriptions Value'
FB_COLUMNS_COST_SUB = 'Cost per subscription'
FB_COLUMNS_PURCHASE = 'Purchases'
FB_COLUMNS_PURCHASE_VALUE = 'Purchases Value'
FB_COLUMNS_COST_PURCHASE = 'Cost per purchase'
FB_COLUMNS_SET_BUDGET = 'Ad Set Budget'
FB_COLUMNS_CAMP_BUDGET = 'Campaign Budget'
FB_COLUMNS_START_DATE = 'Reporting starts'
FB_COLUMNS_END_DATE = 'Reporting ends'
FB_COLUMNS_DELIVERY = 'Delivery'
FB_COLUMNS_DELIVERY_STR = 'Delivery Str'
FB_COLUMNS_CREATE_DATE = 'Created Date'   # The start and end dates of your ad sets. This column does not apply to campaigns or ads, only ad sets.
## db
FB_COLUMNS_GAME_PLATFORM = 'game_platform'
FB_COLUMNS_AGENT_LINE = 'agent_line'
FB_COLUMNS_CREATE_TIME = 'create_time'
FB_COLUMNS_DATA_TIME = 'date'
FB_COLUMNS_DEV_ID = 'dev_id'
FB_COLUMNS_TIMEZONE = 'timezone_name'
FB_COLUMNS_LEVEL = 'level'
## appsflyer
AF_COLUMNS_SELECTED_TIMEZONE = 'selected_timezone'
AF_COLUMNS_APPSFLYER_ID = 'appsflyer_id'
AF_COLUMNS_EVENT_REVENUE = 'event_revenue'


# fb报表中文英文映射
FB_EN_CN_MAP = {
    '帐户名称': FB_COLUMNS_ACCOUNT_NAME,
    '广告系列名称': FB_COLUMNS_CAMP_NAME,
    '广告组名称': FB_COLUMNS_SET_NAME,
    '广告组编号': FB_COLUMNS_SET_ID,
    '广告名称': FB_COLUMNS_AD_NAME,
    '覆盖人数': FB_COLUMNS_REACH,
    '展示次数': FB_COLUMNS_IMPRESSION,
    '频次': FB_COLUMNS_FREQUENCY,
    '花费金额 (USD)': FB_COLUMNS_SPENT,
    '已花费金额 (USD)': FB_COLUMNS_SPENT,
    # '单日': 'Day',
    '链接点击量': FB_COLUMNS_LINK_CLICKS,
    '完成注册次数': FB_COLUMNS_REG,
    '单次完成注册费用': FB_COLUMNS_COST_REG,
    '订阅次数': FB_COLUMNS_SUB,
    '单次订阅费用': FB_COLUMNS_COST_SUB,
    '购物次数': FB_COLUMNS_PURCHASE,
    '单次购物费用': FB_COLUMNS_COST_PURCHASE,
    '广告组预算': FB_COLUMNS_SET_BUDGET,
    '广告系列预算': FB_COLUMNS_CAMP_BUDGET,
    '报告开始日期': FB_COLUMNS_START_DATE,
    '报告结束日期': FB_COLUMNS_END_DATE,
    '投放状态': FB_COLUMNS_DELIVERY_STR,
    '开始日期': FB_COLUMNS_CREATE_DATE,
    # '创建日期': FB_COLUMNS_CREATE_DATE,
}

# fb delivery状态
FB_DELIVERY_STATUS = {
    'ACTIVE': '投放中',
    'PAUSED': '已暂停',
    'ARCHIVED': '已归档',
    'DELETED': '已删除',
    'INACTIVE': '非活跃',
    'COMPLETED': '完成',
    'REJECTED': '被拒',
}


FB_EN_DB_MAP = {
    'account_name': FB_COLUMNS_ACCOUNT_NAME,
    'campaign_name': FB_COLUMNS_CAMP_NAME,
    'campaign_id': FB_COLUMNS_CAMP_ID,
    'ad_set_name': FB_COLUMNS_SET_NAME,
    'ad_set_id': FB_COLUMNS_SET_ID,
    'ad_name': FB_COLUMNS_AD_NAME,
    'ad_id': FB_COLUMNS_AD_ID,
    # '覆盖人数': FB_COLUMNS_REACH,
    'impressions': FB_COLUMNS_IMPRESSION,
    'frequency': FB_COLUMNS_FREQUENCY,
    'amount_spent': FB_COLUMNS_SPENT,
    'clicks_all': FB_COLUMNS_LINK_CLICKS,
    'complete_registration': FB_COLUMNS_REG,
    # '单次完成注册费用': FB_COLUMNS_COST_REG,
    'subscribe_website': FB_COLUMNS_SUB,                # 原 '订阅次数'
    'subscribe_website_values': FB_COLUMNS_SUB_VALUE,   # 原 '订阅价值'
    'purchases': FB_COLUMNS_PURCHASE,                   # 原 '购物次数'
    'purchases_value': FB_COLUMNS_PURCHASE_VALUE,       # 原 '购物价值'
    'adset_budget': FB_COLUMNS_SET_BUDGET,
    'cam_budget': FB_COLUMNS_CAMP_BUDGET,
    'delivery': FB_COLUMNS_DELIVERY,
    'delivery_str': FB_COLUMNS_DELIVERY_STR,
    'create_time': FB_COLUMNS_CREATE_DATE,
    # 'day': FB_COLUMNS_START_DATE,
    # '报告结束日期': FB_COLUMNS_END_DATE,               # 找不到对应的替换字段，保持不变
}