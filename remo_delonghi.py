import argparse
import json
from datetime import datetime
from remo import NatureRemoLocalAPI


def build_frame(power=1, eco=0, auto=0, level=3, mode=1, temp=22, light=3,
                minute=None, second=None, hour=None, day=1,
                auto_temp=22, mode1_temp=22, mode2_temp=10, mode3_temp=5):
    """設定値から10バイトのフレームを生成する.
    時計フィールド: Byte4 = (day << 5) | hour, Byte5 = 分 (0〜59),
    Byte10 = 0x80 | 秒 (0〜59). hour/minute/second 省略時は現在時刻を使う
    """
    if not 1 <= day <= 7:
        raise ValueError(f"day must be 1-7: {day}")
    now = datetime.now()
    if hour is None:
        hour = now.hour
    if not 0 <= hour <= 23:
        raise ValueError(f"hour must be 0-23: {hour}")
    byte4 = (day << 5) | hour
    byte5 = now.minute if minute is None else minute
    if not 0 <= byte5 <= 59:
        raise ValueError(f"minute (Byte5) must be 0-59: {byte5}")
    sec = now.second if second is None else second
    if not 0 <= sec <= 59:
        raise ValueError(f"second must be 0-59: {sec}")
    byte10 = 0x80 | sec

    # temp は現在のモードの温度. 他モードは保存温度をそのまま載せる
    m1 = temp if (mode == 1 and not auto) else mode1_temp
    m2 = temp if (mode == 2 and not auto) else mode2_temp
    m3 = temp if (mode == 3 and not auto) else mode3_temp
    at = temp if auto else auto_temp
    hi6 = 0x0 if power == 0 else (0x5 if auto else mode)
    byte6 = (hi6 << 4) | m3
    byte7 = (level << 5) | m2
    byte8 = 0x80 | m1 | (0x40 if eco else 0)
    byte9 = (light << 5) | at
    return [0x55, 0x55, 0x55, byte4, byte5, byte6, byte7, byte8, byte9, byte10]


def frame_to_data(frame):
    bits = "".join(f"{b:08b}" for b in frame)
    data = [9476, 4087]
    for bit in bits:
        data += [550, 1660 if bit == "1" else 605]
    data.append(550)
    return data


def main():
    ap = argparse.ArgumentParser(description="デロンギヒーターを任意設定で操作")
    ap.add_argument("--IP", type=str, default="192.168.255.255")
    ap.add_argument("--power", type=int, default=1, choices=(0, 1))
    ap.add_argument("--eco", type=int, default=0, choices=(0, 1))
    ap.add_argument("--auto", type=int, default=0, choices=(0, 1))
    ap.add_argument("--level", type=int, default=3, choices=(1, 2, 3))
    ap.add_argument("--mode", type=int, default=1, choices=(1, 2, 3))
    ap.add_argument("--temp", type=int, default=22, choices=range(5, 29))
    ap.add_argument("--light", type=int, default=3, choices=(1, 2, 3))
    args = ap.parse_args()

    frame = build_frame(args.power, args.eco, args.auto, args.level, args.mode, args.temp, args.light)
    message = json.dumps({"format": "us", "freq": 42, "data": frame_to_data(frame)})
    local_api = NatureRemoLocalAPI(args.IP)
    local_api.send_ir_signal(message)


if __name__ == "__main__":
    main()
