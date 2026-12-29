"""Local-only Xiaomi fan test. Run in a Windows terminal."""
import getpass
import ipaddress
import ctypes as ct
import hashlib
import hmac
import json
import socket
import struct
import re
import sys
import time
import warnings


SWING = {"did": "2-6", "siid": 2, "piid": 6}


class TestError(Exception):
    pass


def aes(data, key, iv, decrypt=False):
    """Windows CNG AES-CBC with block padding. No third-party modules."""
    lib = ct.WinDLL("bcrypt.dll", winmode=0x800)
    alg, handle = ct.c_void_p(), ct.c_void_p()
    def check(status):
        if status:
            raise TestError(f"Windows AES error {status & 0xffffffff:08x}")
    check(lib.BCryptOpenAlgorithmProvider(ct.byref(alg), "AES", None, 0))
    try:
        mode = ct.create_unicode_buffer("ChainingModeCBC")
        check(lib.BCryptSetProperty(alg, "ChainingMode", mode, ct.sizeof(mode), 0))
        check(lib.BCryptGenerateSymmetricKey(alg, ct.byref(handle), None, 0, key, len(key), 0))
        try:
            out = ct.create_string_buffer(len(data) + 16)
            size = ct.c_ulong()
            fn = lib.BCryptDecrypt if decrypt else lib.BCryptEncrypt
            check(fn(handle, data, len(data), None, ct.create_string_buffer(iv), 16,
                     out, len(out), ct.byref(size), 1))
            return out.raw[:size.value]
        finally:
            lib.BCryptDestroyKey(handle)
    finally:
        lib.BCryptCloseAlgorithmProvider(alg, 0)


def digest(data):
    return hashlib.md5(data).digest()


class Device:
    def __init__(self, ip, token):
        self.addr = (ip, 54321)
        self.token = bytes.fromhex(token)
        self.key = digest(self.token)
        self.iv = digest(self.key + self.token)
        self.seq = int(time.time()) % 1000000

    def send(self, method, params):
        self.seq += 1
        body = json.dumps(dict(id=self.seq, method=method, params=params),
                          separators=(",", ":")).encode() + b"\0"
        payload = aes(body, self.key, self.iv)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(3)
            sock.connect(self.addr)
            sock.send(bytes.fromhex("21310020") + b"\xff" * 28)
            try:
                hello = sock.recv(4096)
            except TimeoutError:
                raise TestError("握手超时，请确认风扇 IP 和 Wi-Fi 连接")
            if len(hello) != 32 or hello[:4] != bytes.fromhex("21310020"):
                raise TestError("握手响应格式异常")
            did, stamp = struct.unpack(">II", hello[8:16])
            header = struct.pack(">HHIII", 0x2131, 32 + len(payload), 0, did,
                                 (stamp + 1) & 0xffffffff)
            sock.send(header + digest(header + self.token + payload) + payload)
            try:
                reply = sock.recv(65535)
            except TimeoutError:
                raise TestError(f"握手成功，{method} 超时。请核对 Token，设备也可能限制局域网控制")
        if (len(reply) <= 32 or reply[:4] != struct.pack(">HH", 0x2131, len(reply))
                or reply[8:12] != hello[8:12]):
            raise TestError("设备响应格式异常")
        if not hmac.compare_digest(reply[16:32], digest(reply[:16] + self.token + reply[32:])):
            raise TestError("响应校验失败，请核对设备 Token")
        msg = json.loads(aes(reply[32:], self.key, self.iv, True).rstrip(b"\0"))
        if msg.get("id") != self.seq:
            raise TestError("响应编号不匹配")
        if "error" in msg:
            code = msg["error"].get("code") if isinstance(msg["error"], dict) else None
            raise TestError(f"{method} 被设备拒绝，code = {code if type(code) is int else '未知'}")
        return msg.get("result")


def request(device, value=None):
    prop = SWING.copy()
    if value is not None:
        prop["value"] = value
    method = "get_properties" if value is None else "set_properties"
    result = device.send(method, [prop])
    if not isinstance(result, list) or len(result) != 1 or not isinstance(result[0], dict):
        raise TestError("返回格式异常")
    item = result[0]
    code = item.get("code")
    if type(code) is not int or code != 0:
        raise TestError(f"{method} 失败，MIOT code = {code if type(code) is int else '未知'}")
    if item.get("siid") != 2 or item.get("piid") != 6:
        raise TestError("返回的属性编号不匹配")
    if value is None:
        if type(item.get("value")) is not bool:
            raise TestError("属性 2/6 不是布尔值，停止测试")
        return item["value"]


def test(device, ask=input, wait=time.sleep):
    initial = request(device)
    print("局域网读取成功，属性 2/6 =", initial)
    ask("请只按一次原装遥控器的左右摇头键，确认风扇有变化后按回车。")
    changed = request(device)
    print("第一次按键后 =", changed)
    ask("请再按一次左右摇头键，恢复原来的状态后按回车。")
    baseline = request(device)
    print("第二次按键后 =", baseline)
    if changed == initial or baseline != initial:
        raise TestError("属性没有随按键切换并复原，未发送写入指令")
    if ask("允许电脑切换左右摇头约 4 秒再恢复？输入 y 确认，其他键退出。").strip().lower() != "y":
        print("只读测试结束。")
        return
    if request(device) != baseline:
        raise TestError("风扇状态已变化，取消写入")
    try:
        print("正在切换左右摇头，请观察风扇。")
        request(device, not baseline)
        wait(1)
        if request(device) == baseline:
            raise TestError("写入后未读到预期变化")
        print("写入并回读成功。")
        wait(3)
    finally:
        print("正在恢复原状态……")
        restored = False
        try:
            request(device, baseline)
            wait(1)
            restored = request(device) == baseline
        finally:
            if not restored:
                print("未能确认恢复，请用遥控器检查左右摇头。原状态 =", baseline)
        if not restored:
            raise TestError("恢复后读数不一致")
        print("已回读确认恢复原状态。")
    print("局域网读写测试通过，请核对实际摇头动作。")


def main():
    if not sys.stdin.isatty():
        raise TestError("请在交互式终端运行")
    try:
        addr = ipaddress.IPv4Address(input("风扇局域网 IPv4 地址 ").strip())
    except ValueError:
        raise TestError("IPv4 地址格式错误")
    if not any(addr in ipaddress.ip_network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise TestError("请使用局域网私有地址")
    print(f"目标 {addr}。请开机并留出摇头空间。现在可以断开外网，保留 Wi-Fi。")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        token = getpass.getpass("输入本机使用的 32 位设备 Token（不回显），按回车确认。").strip()
    if not re.fullmatch("[0-9a-fA-F]{32}", token):
        raise TestError("Token 应为 32 个十六进制字符")
    test(Device(str(addr), token))


if __name__ == "__main__":
    try:
        main()
    except TestError as exc:
        sys.exit(str(exc))
    except (KeyboardInterrupt, EOFError):
        sys.exit("已中止。")
    except Exception as exc:
        sys.exit(f"测试未完成，错误类型 {type(exc).__name__}。请核对 IP、Token 和局域网连接。")
