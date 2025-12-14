from datetime import datetime, date, timedelta, timezone
import pandas as pd
import pytz
from const import *

def trans_timezone(origin_datetime, origin_timezone=TIMEZONE_UTC, target_timezone=TIMEZONE_UTC):
    """
    将时间从一个时区转换到另一个时区。

    :param origin_datetime: 原始时间，可以是 datetime.datetime 或 datetime.date 对象，
                            或符合 'YYYY-MM-DD HH:MM:SS' 或 'YYYY-MM-DD' 格式的字符串。
    :param origin_timezone: 原始时区，字符串格式，如 'UTC' 或 'Asia/Shanghai'。
    :param target_timezone: 目标时区，字符串格式，如 'Asia/Shanghai'。
    :return: 转换后的时间，datetime对象。
    :raises ValueError: 如果 origin_datetime 类型不正确或字符串格式无法解析。
    :raises pytz.UnknownTimeZoneError: 如果 origin_timezone 或 target_timezone 不存在。
    """
    
    # 步骤1：将输入统一转换为 datetime.datetime 对象
    if isinstance(origin_datetime, date) and not isinstance(origin_datetime, datetime):
        # 如果是 date 类型，转换为 datetime（午夜时间）
        origin_datetime_obj = datetime(origin_datetime.year, origin_datetime.month, origin_datetime.day, 0, 0, 0)
    elif isinstance(origin_datetime, datetime):
        # 如果已经是 datetime 类型，直接使用
        origin_datetime_obj = origin_datetime
    elif isinstance(origin_datetime, str):
        # 如果是字符串，尝试解析
        try:
            origin_datetime_obj = datetime.strptime(origin_datetime, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                origin_datetime_obj = datetime.strptime(origin_datetime, '%Y-%m-%d')
            except ValueError:
                raise ValueError(
                    f"origin_datetime string '{origin_datetime}' must be in 'YYYY-MM-DD HH:MM:SS' or 'YYYY-MM-DD' format."
                )
    else:
        raise ValueError("origin_datetime must be a datetime.datetime, datetime.date object, or a string.")

    # 步骤2：处理时区信息
    try:
        origin_tz = pytz.timezone(origin_timezone)
    except pytz.UnknownTimeZoneError:
        raise pytz.UnknownTimeZoneError(f"Original timezone '{origin_timezone}' not found. Please check the name.")

    # 如果 datetime 对象没有时区信息，则添加原始时区
    if origin_datetime_obj.tzinfo is None or origin_datetime_obj.tzinfo.utcoffset(origin_datetime_obj) is None:
        # 如果是 naive datetime，使用 localize 添加时区信息
        aware_origin_datetime = origin_tz.localize(origin_datetime_obj)
    else:
        # 如果已经有时区信息，转换到原始时区
        aware_origin_datetime = origin_datetime_obj.astimezone(origin_tz)

    # 步骤3：转换到目标时区
    try:
        target_tz = pytz.timezone(target_timezone)
    except pytz.UnknownTimeZoneError:
        raise pytz.UnknownTimeZoneError(f"Target timezone '{target_timezone}' not found. Please check the name.")

    target_datetime = aware_origin_datetime.astimezone(target_tz)

    return target_datetime

if __name__ == "__main__":
    # 测试不同类型的输入
    
    print("--- 测试 datetime.datetime 类型 ---")
    test_datetime = datetime(2024, 1, 1, 12, 0, 0)
    result = trans_timezone(test_datetime, origin_timezone='UTC', target_timezone='Asia/Kolkata')
    print(f"原始时间 (datetime): {test_datetime}")
    print(f"转换后时间: {result}")
    print()
    
    print("--- 测试 datetime.date 类型 ---")
    test_date = date(2024, 1, 1)
    result = trans_timezone(test_date, origin_timezone='UTC', target_timezone='Asia/Shanghai')
    print(f"原始时间 (date): {test_date}")
    print(f"转换后时间: {result}")
    print()
    
    print("--- 测试字符串类型 ---")
    test_str = '2024-01-01 12:00:00'
    result = trans_timezone(test_str, origin_timezone='UTC', target_timezone='Asia/Kolkata')
    print(f"原始时间 (string): {test_str}")
    print(f"转换后时间: {result}")
    print()
    
    print("--- 测试日期字符串 ---")
    test_date_str = '2024-01-01'
    result = trans_timezone(test_date_str, origin_timezone='Asia/Shanghai', target_timezone='America/New_York')
    print(f"原始时间 (date string): {test_date_str}")
    print(f"转换后时间: {result}")

    # --- Test Cases ---

    print("--- Testing with datetime.datetime object ---")
    # This test_dt_obj is a NAIVE datetime. It means "12:00:00, no specific timezone".
    # We tell trans_timezone that this 12:00:00 should be INTERPRETED AS UTC.
    test_dt_obj = datetime(2024, 1, 1, 12, 0, 0)
    converted_dt = trans_timezone(test_dt_obj, origin_timezone='UTC', target_timezone='Asia/Kolkata')
    # Expected: 2024-01-01 17:30:00+05:30 (Kolkata is UTC+5:30).
    # Because 12:00 UTC + 5:30 = 17:30 Kolkata.
    print(f"Original (datetime.datetime, NAIVE, interpreted as UTC): {test_dt_obj}")
    print(f"Converted to Asia/Kolkata: {converted_dt}")

    # Correctly constructing expected value:
    # 1. Take the naive input time.
    # 2. Localize it to the origin timezone (as the function would).
    # 3. Convert that aware time to the target timezone.
    expected_aware_in_origin_tz = pytz.timezone('UTC').localize(datetime(2024, 1, 1, 12, 0, 0))
    expected_kolkata_aware = expected_aware_in_origin_tz.astimezone(pytz.timezone('Asia/Kolkata'))

    assert converted_dt.timestamp() == expected_kolkata_aware.timestamp(), \
        f"Assertion Failed for datetime.datetime: Converted={converted_dt.isoformat()}, Expected={expected_kolkata_aware.isoformat()}"
    print("Test Passed: datetime.datetime conversion.\n")


    print("--- Testing with datetime.date object ---")
    # This will be converted to datetime(2024, 1, 1, 0, 0, 0) NAIVE
    # We tell trans_timezone that this 00:00:00 should be INTERPRETED AS UTC.
    test_date_obj = date(2024, 1, 1)
    converted_date = trans_timezone(test_date_obj, origin_timezone='UTC', target_timezone='Asia/Shanghai')
    # Expected: 2024-01-01 08:00:00+08:00 (Shanghai is UTC+8).
    # Because 00:00 UTC + 8:00 = 08:00 Shanghai.
    print(f"Original (datetime.date, NAIVE, interpreted as UTC): {test_date_obj}")
    print(f"Converted to Asia/Shanghai: {converted_date}")

    expected_aware_in_origin_tz_date = pytz.timezone('UTC').localize(datetime(2024, 1, 1, 0, 0, 0))
    expected_shanghai_aware = expected_aware_in_origin_tz_date.astimezone(pytz.timezone('Asia/Shanghai'))

    assert converted_date.timestamp() == expected_shanghai_aware.timestamp(), \
        f"Assertion Failed for datetime.date: Converted={converted_date.isoformat()}, Expected={expected_shanghai_aware.isoformat()}"
    print("Test Passed: datetime.date conversion.\n")


    print("--- Testing with string 'YYYY-MM-DD HH:MM:SS' ---")
    # This will be parsed to datetime(2024, 1, 1, 12, 0, 0) NAIVE
    # We tell trans_timezone that this 12:00:00 should be INTERPRETED AS UTC.
    test_str_full = '2024-01-01 12:00:00'
    converted_str_full = trans_timezone(test_str_full, origin_timezone='UTC', target_timezone='Europe/London')
    # Expected: 2024-01-01 12:00:00+00:00 (London is UTC in Jan).
    # Because 12:00 UTC + 0:00 = 12:00 London.
    print(f"Original (string full, NAIVE, interpreted as UTC): {test_str_full}")
    print(f"Converted to Europe/London: {converted_str_full}")

    expected_aware_in_origin_tz_str_full = pytz.timezone('UTC').localize(datetime(2024, 1, 1, 12, 0, 0))
    expected_london_aware = expected_aware_in_origin_tz_str_full.astimezone(pytz.timezone('Europe/London'))

    assert converted_str_full.timestamp() == expected_london_aware.timestamp(), \
        f"Assertion Failed for string full: Converted={converted_str_full.isoformat()}, Expected={expected_london_aware.isoformat()}"
    print("Test Passed: string full format conversion.\n")


    print("--- Testing with string 'YYYY-MM-DD' ---")
    # This will be parsed to datetime(2024, 1, 1, 0, 0, 0) NAIVE
    # We tell trans_timezone that this 00:00:00 should be INTERPRETED AS Asia/Shanghai.
    test_str_date = '2024-01-01'
    converted_str_date = trans_timezone(test_str_date, origin_timezone='Asia/Shanghai', target_timezone='America/New_York')
    # Expected: 2024-01-01 00:00:00 CST (Shanghai, UTC+8) -> UTC 2023-12-31 16:00:00
    # UTC 2023-12-31 16:00:00 -> New York (EST, UTC-5) 2023-12-31 11:00:00-05:00.
    print(f"Original (string date-only, NAIVE, interpreted as Asia/Shanghai): {test_str_date}")
    print(f"Converted to America/New_York: {converted_str_date}")

    expected_aware_in_origin_tz_str_date = pytz.timezone('Asia/Shanghai').localize(datetime(2024, 1, 1, 0, 0, 0))
    expected_newyork_aware = expected_aware_in_origin_tz_str_date.astimezone(pytz.timezone('America/New_York'))

    assert converted_str_date.timestamp() == expected_newyork_aware.timestamp(), \
        f"Assertion Failed for string date-only: Converted={converted_str_date.isoformat()}, Expected={expected_newyork_aware.isoformat()}"
    print("Test Passed: string date-only format conversion.\n")


    print("--- Testing with invalid string format ---")
    try:
        trans_timezone('2024/01/01', target_timezone='Asia/Kolkata')
    except ValueError as e:
        print(f"Caught expected error for invalid string: {e}\n")

    print("--- Testing with non-datetime/date/str object ---")
    try:
        trans_timezone(12345, target_timezone='Asia/Kolkata')
    except ValueError as e:
        print(f"Caught expected error for invalid type: {e}\n")

    print("--- Testing with a datetime.datetime object that already has tzinfo ---")
    # Simulate a datetime object that is already timezone-aware (e.g., from a database or another system)
    berlin_tz = pytz.timezone('Europe/Berlin')
    aware_dt_from_db = datetime(2024, 1, 1, 12, 0, 0, tzinfo=berlin_tz) # This is already AWARE and in Berlin TZ.
    converted_aware_dt = trans_timezone(aware_dt_from_db, origin_timezone='Europe/Berlin', target_timezone='Asia/Shanghai')
    # Expected: Berlin (UTC+1) 12:00:00 -> UTC 11:00:00 -> Shanghai (UTC+8) 19:00:00.
    print(f"Original (aware datetime.datetime, Europe/Berlin): {aware_dt_from_db}")
    print(f"Converted to Asia/Shanghai: {converted_aware_dt}")

    # For an already aware datetime, the origin_timezone parameter tells the function
    # which timezone this aware datetime IS IN. So we just need to convert this
    # already aware datetime to the target timezone.
    expected_shanghai_from_berlin_aware = aware_dt_from_db.astimezone(pytz.timezone('Asia/Shanghai'))

    assert converted_aware_dt.timestamp() == expected_shanghai_from_berlin_aware.timestamp(), \
        f"Assertion Failed for already aware datetime: Converted={converted_aware_dt.isoformat()}, Expected={expected_shanghai_from_berlin_aware.isoformat()}"
    print("Test Passed: already aware datetime conversion.\n")