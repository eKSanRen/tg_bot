from const import *
from tools import *
import pandas as pd
from db.clients import mysql_client

def get_ad_advance_detail(agent_code, channel_code, level=LEVEL_CAMPAIGN, ad_id=None):
    """
    获取广告高级报表数据
        agent_code: 游戏平台
        channel_code: 代理线
        level: 层级
        ad_id: 广告ID（可选）
    """
    base_conditions = f"""
        B.game_platform = '{agent_code}'
        AND B.agent_line = '{channel_code}'
        AND B.level = '{level}'
        AND A.level = '{level}'
        AND hour(A.date) == 0
    """

    if ad_id is not None:
        base_conditions += f" AND B.ad_id = '{ad_id}'"

    if level == LEVEL_CAMPAIGN:
        a_name = 'campaign_name'
        a_id = 'campaign_id'
    elif level == LEVEL_AD_SET:
        a_name = 'ad_set_name'
        a_id = 'ad_set_id'
    elif level == LEVEL_AD:
        a_name = 'ad_name'
        a_id = 'ad_id'

    query = f"""
        SELECT
            B.*, A.{a_name} 
        FROM
            ad_advance_detail as B
        INNER JOIN
            ad_hourly_detail as A
        on
            B.ad_id = A.{a_id} 
        WHERE
            {base_conditions}
        ORDER BY
            install_date, time_diff
    """

    bi_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(bi_data)

def get_ad_advance_max_days(agent_code, channel_code, level=LEVEL_CAMPAIGN, ad_id=None):
    query = f"""
                SELECT max(time_diff)
                FROM 
                    ad_advance_detail
                WHERE 
                    game_platform='{agent_code}'
                    AND agent_line='{channel_code}'
                    AND ad_id='{ad_id}'
                    AND level='{level}'
            """

    bi_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(bi_data)

if __name__ == "__main__":
    # 示例调用
    agent_code = '777game'
    channel_code = '80030'
    level = LEVEL_CAMPAIGN
    ad_id = '120230382760480221'  # 可以指定特定广告ID

    df = get_ad_advance_detail(agent_code, channel_code, level, ad_id)
    print(df)