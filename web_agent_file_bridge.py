#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web Agent Local File Bridge
版本: v2.0
功能: 为网页端AI Agent提供本地文件系统访问能力
新增: 文件搜索、目录列表、文件删除、文件信息查询功能
"""

import sys
import os
import socket
import configparser
import argparse
import json
import uuid
import shutil
import tempfile
import time
import re
import fnmatch
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from threading import Lock
from collections import defaultdict

# ==================== 备份管理器 ====================

class BackupManager:
    """文件备份管理器"""

    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.enable_backup = config.getboolean('security', 'enable_backup', True)
        self.backup_keep_count = config.getint('security', 'backup_keep_count', 3)

        # 设置备份目录
        self.backup_dir = config.get('security', 'backup_dir', '')
        if not self.backup_dir:
            # 使用系统临时目录
            self.backup_dir = os.path.join(tempfile.gettempdir(), 'web-agent-backup')

        # 确保备份目录存在
        os.makedirs(self.backup_dir, exist_ok=True)

    def backup_file(self, file_path):
        """
        备份文件
        返回: (success, backup_path, error_msg)
        """
        if not self.enable_backup:
            return True, None, ""

        if not os.path.exists(file_path):
            return True, None, "文件不存在，无需备份"

        try:
            # 生成备份文件名
            filename = os.path.basename(file_path)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

            # 查找该文件已有的备份数量
            existing_backups = []
            for f in os.listdir(self.backup_dir):
                if f.startswith(filename + '.bak.'):
                    existing_backups.append(f)

            # 如果超过保留数量，删除最旧的备份
            if len(existing_backups) >= self.backup_keep_count:
                existing_backups.sort()
                for old_backup in existing_backups[:len(existing_backups) - self.backup_keep_count + 1]:
                    old_backup_path = os.path.join(self.backup_dir, old_backup)
                    try:
                        os.remove(old_backup_path)
                        self.logger.info(f"删除旧备份: {old_backup_path}")
                    except:
                        pass

            # 创建新备份
            backup_filename = f"{filename}.bak.{timestamp}"
            backup_path = os.path.join(self.backup_dir, backup_filename)

            shutil.copy2(file_path, backup_path)
            self.logger.info(f"文件已备份: {file_path} -> {backup_path}")

            return True, backup_path, ""

        except Exception as e:
            error_msg = f"备份文件失败: {str(e)}"
            self.logger.error(error_msg)
            return False, None, error_msg


# ==================== 编码检测工具 ====================

class EncodingDetector:
    """文件编码检测器"""

    # 常见编码列表，按优先级排序
    ENCODINGS = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'big5', 'shift_jis', 'euc-kr', 'ascii', 'latin-1']

    @staticmethod
    def detect_encoding(file_path, max_bytes=8192):
        """
        检测文件编码
        返回: (encoding, confidence)
        """
        # 首先尝试使用BOM检测
        encoding = EncodingDetector._detect_by_bom(file_path)
        if encoding:
            return encoding, 1.0

        # 读取文件内容用于编码检测
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(max_bytes)
        except Exception as e:
            return 'utf-8', 0.0

        # 尝试按优先级逐个编码测试
        for enc in EncodingDetector.ENCODINGS:
            try:
                decoded = raw_data.decode(enc)
                # 检查解码后的内容是否有效
                if EncodingDetector._is_valid_text(decoded):
                    # 计算置信度（简化版本）
                    confidence = 0.8
                    if enc == 'utf-8':
                        confidence = 0.95
                    return enc, confidence
            except (UnicodeDecodeError, LookupError):
                continue

        # 如果所有编码都失败，使用latin-1（永远不会失败）
        return 'latin-1', 0.1

    @staticmethod
    def _detect_by_bom(file_path):
        """通过BOM检测编码"""
        boms = {
            b'\xef\xbb\xbf': 'utf-8',
            b'\xff\xfe': 'utf-16-le',
            b'\xfe\xff': 'utf-16-be',
            b'\xff\xfe\x00\x00': 'utf-32-le',
            b'\x00\x00\xfe\xff': 'utf-32-be'
        }

        try:
            with open(file_path, 'rb') as f:
                bom = f.read(4)
                for bom_bytes, encoding in boms.items():
                    if bom.startswith(bom_bytes):
                        return encoding
        except:
            pass

        return None

    @staticmethod
    def _is_valid_text(text):
        """检查文本是否有效"""
        if not text:
            return True

        # 检查是否有过多的控制字符（除了常见的换行、制表符等）
        control_chars = sum(1 for c in text if ord(c) < 32 and c not in '\n\r\t')
        if len(text) > 0 and control_chars / len(text) > 0.3:
            return False

        # 检查是否有过多的替换字符
        if '\ufffd' in text:
            # 如果替换字符占比过高，可能是解码错误
            if text.count('\ufffd') / len(text) > 0.1:
                return False

        return True

    @staticmethod
    def read_file(file_path, encoding=None):
        """
        读取文件内容
        返回: (content, actual_encoding, error)
        """
        if not os.path.exists(file_path):
            return None, "", f"文件不存在: {file_path}"

        if not os.path.isfile(file_path):
            return None, "", f"路径不是文件: {file_path}"

        # 如果指定了编码，直接使用
        if encoding:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                return content, encoding, ""
            except UnicodeDecodeError:
                # 指定编码失败，尝试自动检测
                pass
            except Exception as e:
                return None, "", f"读取文件失败: {str(e)}"

        # 自动检测编码
        detected_encoding, _ = EncodingDetector.detect_encoding(file_path)

        try:
            with open(file_path, 'r', encoding=detected_encoding) as f:
                content = f.read()
            return content, detected_encoding, ""
        except Exception as e:
            return None, "", f"读取文件失败: {str(e)}"

# ==================== 配置管理 ====================

class Config:
    """配置管理类"""

    def __init__(self, config_path=None):
        self.config = configparser.ConfigParser()

        # 默认配置
        self.defaults = {
            'server': {
                'port': '8080',
                'host': '0.0.0.0'
            },
            'security': {
                'white_list_dirs': '',
                'rate_limit': '600',
                'enable_backup': 'true',
                'backup_keep_count': '3'
            },
            'security.cors': {
                'allowed_methods': 'GET, POST, OPTIONS',
                'allowed_headers': 'Content-Type, X-Requested-With',
                'max_age': '86400'
            },
            'log': {
                'enable_console_log': 'true',
                'enable_file_log': 'false',
                'log_keep_days': '7'
            }
        }

        # 如果没有指定配置文件，尝试使用默认的 config.ini
        if not config_path:
            config_path = 'config.ini'

        if os.path.exists(config_path):
            self.config.read(config_path, encoding='utf-8')
        else:
            # 使用默认配置
            for section, options in self.defaults.items():
                self.config[section] = options

    def get(self, section, key, fallback=None):
        """获取配置项"""
        try:
            return self.config.get(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            if fallback is not None:
                return fallback
            return self.defaults.get(section, {}).get(key, '')

    def getint(self, section, key, fallback=0):
        """获取整数配置项"""
        try:
            return self.config.getint(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return int(self.defaults.get(section, {}).get(key, fallback))

    def getboolean(self, section, key, fallback=False):
        """获取布尔配置项"""
        try:
            return self.config.getboolean(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return self.defaults.get(section, {}).get(key, str(fallback)).lower() == 'true'

    def getlist(self, section, key, separator=';', fallback=None):
        """获取列表配置项"""
        value = self.get(section, key, '')
        if not value:
            return fallback or []
        return [v.strip() for v in value.split(separator) if v.strip()]


# ==================== 端口管理 ====================

class PortManager:
    """端口管理类"""

    def __init__(self, start_port=8080, max_port=8090):
        self.start_port = start_port
        self.max_port = max_port

    def is_port_available(self, port, host='0.0.0.0'):
        """检查端口是否可用"""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, port))
                return True
            except OSError:
                return False

    def find_available_port(self, preferred_port=None):
        """查找可用端口"""
        if preferred_port:
            if self.is_port_available(preferred_port):
                return preferred_port

        for port in range(self.start_port, self.max_port + 1):
            if self.is_port_available(port):
                return port

        raise RuntimeError(f"无法在 {self.start_port}-{self.max_port} 端口范围内找到可用端口")


# ==================== 日志系统 ====================

class Logger:
    """日志系统"""

    def __init__(self, config):
        self.config = config
        self.enable_console = config.getboolean('log', 'enable_console_log', True)
        self.enable_file = config.getboolean('log', 'enable_file_log', False)

        # 设置日志文件目录
        if self.enable_file:
            self.log_dir = config.get('log', 'log_dir', './logs')
            os.makedirs(self.log_dir, exist_ok=True)

    def log(self, level, message, request_id=None):
        """输出日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        req_id_str = f"[{request_id}]" if request_id else "[----]"

        log_line = f"{timestamp} {level:5s} {req_id_str} {message}"

        if self.enable_console:
            print(log_line, file=sys.stderr if level == 'ERROR' else sys.stdout)

        if self.enable_file and hasattr(self, 'log_dir'):
            # 按天切割日志
            log_file = os.path.join(self.log_dir, f"bridge_{datetime.now().strftime('%Y%m%d')}.log")
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_line + '\n')

    def info(self, message, request_id=None):
        self.log('INFO', message, request_id)

    def warn(self, message, request_id=None):
        self.log('WARN', message, request_id)

    def error(self, message, request_id=None):
        self.log('ERROR', message, request_id)


# ==================== 限流器 ====================

class RateLimiter:
    """请求限流器"""

    def __init__(self, max_requests_per_minute=600):
        self.max_requests = max_requests_per_minute
        self.requests = defaultdict(list)
        self.lock = Lock()

    def is_allowed(self, ip):
        """检查IP是否允许请求"""
        now = time.time()
        one_minute_ago = now - 60

        with self.lock:
            # 清理过期的请求记录
            self.requests[ip] = [req_time for req_time in self.requests[ip]
                                 if req_time > one_minute_ago]

            # 检查是否超过限制
            if len(self.requests[ip]) >= self.max_requests:
                return False

            # 记录当前请求
            self.requests[ip].append(now)
            return True


# ==================== 路径安全引擎 ====================

class PathSecurityEngine:
    """路径安全引擎 - 负责所有路径安全校验"""

    # Windows 系统保留名称
    WINDOWS_RESERVED_NAMES = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }

    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.white_list_dirs = self._load_white_list()

    def _load_white_list(self):
        """加载白名单目录配置"""
        white_list = self.config.getlist('security', 'white_list_dirs', separator=';')

        # 规范化所有白名单目录
        normalized_dirs = []
        for dir_path in white_list:
            norm_path = self._normalize_path(dir_path)
            if os.path.isdir(norm_path):
                normalized_dirs.append(norm_path)
                self.logger.info(f"加载白名单目录: {norm_path}")
            else:
                self.logger.warn(f"白名单目录不存在，已跳过: {dir_path}")

        if not normalized_dirs:
            self.logger.warn("未配置有效的白名单目录！")

        return normalized_dirs

    def _normalize_path(self, path):
        """规范化路径 - 处理Windows路径问题"""
        if not path:
            return ''

        # 去除首尾空格
        path = path.strip()

        # 统一使用反斜杠
        path = path.replace('/', '\\')

        # 如果是相对路径，转换为绝对路径
        if not os.path.isabs(path):
            path = os.path.abspath(path)

        # 规范化路径（消除 . 和 ..）
        try:
            path = os.path.normpath(path)
        except:
            pass

        # 确保路径以反斜杠结尾（如果是目录）
        if path and not path.endswith('\\'):
            # 检查是否为目录
            if os.path.isdir(path):
                path += '\\'

        return path

    def _check_path_traversal(self, path):
        """检查路径穿越攻击"""
        # 检查是否包含 ..
        if '..' in path or path.endswith('.'):
            return True, "路径包含非法字符或相对路径引用"

        # 检查是否包含 ~ (用户目录)
        if '~' in path:
            return True, "路径包含用户目录引用"

        # 检查是否包含符号链接可能的表示
        if '$' in path:  # Windows 环境变量
            return True, "路径包含环境变量引用"

        return False, ""

    def _check_windows_specific(self, path):
        """检查Windows特定安全规则"""
        # 检查UNC路径 (\\开头)
        if path.startswith('\\\\'):
            return True, "UNC网络路径被禁止"

        # 检查设备路径 (\\.\ 或 \\?\)
        if path.startswith('\\\\.\\') or path.startswith('\\\\?\\'):
            return True, "设备路径被禁止"

        # 检查系统保留名称
        # 提取文件名（不含扩展名）
        filename = os.path.basename(path)
        name_without_ext = os.path.splitext(filename)[0].upper()

        if name_without_ext in self.WINDOWS_RESERVED_NAMES:
            return True, f"系统保留名称 {name_without_ext} 被禁止"

        return False, ""

    def _check_white_list(self, abs_path):
        """检查路径是否在白名单内"""
        if not self.white_list_dirs:
            return False, "未配置白名单目录"

        # 规范化待检查路径
        norm_path = self._normalize_path(abs_path)

        # 检查是否在任一白名单目录内
        for white_dir in self.white_list_dirs:
            # 确保白名单目录以反斜杠结尾
            if not white_dir.endswith('\\'):
                white_dir += '\\'

            # 检查路径是否以白名单目录开头
            if norm_path.startswith(white_dir):
                return True, ""

        return False, "路径不在白名单目录内"

    def validate_path(self, path):
        """
        验证路径安全性
        返回: (is_valid, absolute_path, error_message)
        """
        if not path:
            return False, "", "路径不能为空"

        # 规范化路径
        abs_path = self._normalize_path(path)

        # 检查路径穿越
        is_traversal, traversal_msg = self._check_path_traversal(abs_path)
        if is_traversal:
            return False, abs_path, traversal_msg

        # 检查Windows特定规则
        is_windows_issue, windows_msg = self._check_windows_specific(abs_path)
        if is_windows_issue:
            return False, abs_path, windows_msg

        # 检查白名单
        is_in_whitelist, whitelist_msg = self._check_white_list(abs_path)
        if not is_in_whitelist:
            return False, abs_path, whitelist_msg

        return True, abs_path, ""


# ==================== HTTP 请求处理器 ====================

class FileBridgeHandler(BaseHTTPRequestHandler):
    """文件桥接HTTP请求处理器"""

    # 类变量，存储共享状态
    config = None
    logger = None
    rate_limiter = None
    path_security = None
    backup_manager = None

    def __init__(self, *args, **kwargs):
        self.request_id = str(uuid.uuid4())
        super().__init__(*args, **kwargs)

    def log_message(self, format, *args):
        """重写日志方法，使用自定义日志系统"""
        self.logger.info(format % args, self.request_id)

    def _set_cors_headers(self):
        """设置CORS响应头"""
        cors_headers = self.config.getlist('security.cors', 'allowed_methods', ',')
        allowed_headers = self.config.getlist('security.cors', 'allowed_headers', ',')
        max_age = self.config.get('security.cors', 'max_age', '86400')

        # 获取请求的Origin
        origin = self.headers.get('Origin', '')

        # 允许的Origin：null, localhost, 127.0.0.1
        allowed_origins = ['null', 'http://localhost', 'http://127.0.0.1']
        if origin and any(allowed in origin for allowed in allowed_origins):
            self.send_header('Access-Control-Allow-Origin', origin)
        elif not origin:
            # 对于没有Origin的请求（如本地文件），也允许
            self.send_header('Access-Control-Allow-Origin', '*')
        else:
            # 对于其他Origin，检查是否是本地网络地址
            # 简单检查：包含192.168., 10., 172.16.-172.31.
            import re
            if re.match(r'https?://(192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[0-1])\.|localhost|127\.0\.0\.1)', origin):
                self.send_header('Access-Control-Allow-Origin', origin)
            else:
                # 不允许的Origin
                self.logger.warn(f"拒绝Origin: {origin}", self.request_id)
                self.send_header('Access-Control-Allow-Origin', 'null')

        self.send_header('Access-Control-Allow-Methods', ', '.join(cors_headers))
        self.send_header('Access-Control-Allow-Headers', ', '.join(allowed_headers))
        self.send_header('Access-Control-Max-Age', max_age)

    def _check_csrf(self):
        """检查CSRF防护"""
        x_requested_with = self.headers.get('X-Requested-With', '')
        if x_requested_with != 'XMLHttpRequest':
            self.logger.warn(f"CSRF检查失败: X-Requested-With={x_requested_with}", self.request_id)
            return False
        return True

    def _check_rate_limit(self):
        """检查请求限流"""
        client_ip = self.client_address[0]
        if not self.rate_limiter.is_allowed(client_ip):
            self.logger.warn(f"限流触发: IP={client_ip}", self.request_id)
            return False
        return True

    def _send_json_response(self, code, msg, data=None, http_status=200):
        """发送JSON响应"""
        response = {
            'code': code,
            'msg': msg,
            'data': data,
            'request_id': self.request_id
        }

        response_json = json.dumps(response, ensure_ascii=False, indent=2)

        self.send_response(http_status)
        self._set_cors_headers()
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(response_json.encode('utf-8')))
        self.end_headers()

        self.wfile.write(response_json.encode('utf-8'))

        method = self.command
        path = self.path
        self.logger.info(f"{method} {path} -> {http_status} ({code})", self.request_id)

    def do_OPTIONS(self):
        """处理OPTIONS预检请求"""
        self.send_response(204)
        self._set_cors_headers()
        self.end_headers()
        self.logger.info("OPTIONS -> 204", self.request_id)

    def do_GET(self):
        """处理GET请求"""
        # 检查CSRF
        if not self._check_csrf():
            self._send_json_response(403, "CSRF检查失败: 缺少X-Requested-With请求头", None, 403)
            return

        # 检查限流
        if not self._check_rate_limit():
            self._send_json_response(429, "请求过于频繁，请稍后再试", None, 429)
            return

        # 解析路径
        parsed_path = urlparse(self.path)

        if parsed_path.path == '/read':
            self._handle_read_request(parsed_path.query)
        elif parsed_path.path == '/search':
            self._handle_search_request(parsed_path.query)
        elif parsed_path.path == '/list':
            self._handle_list_request(parsed_path.query)
        elif parsed_path.path == '/info':
            self._handle_info_request(parsed_path.query)
        elif parsed_path.path == '/health':
            self._send_json_response(0, "服务正常", {'status': 'ok'})
        else:
            self._send_json_response(404, "接口不存在", None, 404)

    def do_POST(self):
        """处理POST请求"""
        # 检查CSRF
        if not self._check_csrf():
            self._send_json_response(403, "CSRF检查失败: 缺少X-Requested-With请求头", None, 403)
            return

        # 检查限流
        if not self._check_rate_limit():
            self._send_json_response(429, "请求过于频繁，请稍后再试", None, 429)
            return

        # 解析路径
        parsed_path = urlparse(self.path)

        # 读取请求体
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8', errors='ignore')

        if parsed_path.path == '/write':
            self._handle_write_request(body)
        elif parsed_path.path == '/mkdir':
            self._handle_mkdir_request(body)
        elif parsed_path.path == '/delete':
            self._handle_delete_request(body)
        else:
            self._send_json_response(404, "接口不存在", None, 404)

    def _validate_and_get_path(self, path):
        """
        验证路径并返回绝对路径
        返回: (is_valid, abs_path, error_msg)
        """
        if not self.path_security:
            return False, "", "路径安全引擎未初始化"

        is_valid, abs_path, error_msg = self.path_security.validate_path(path)

        if not is_valid:
            self.logger.warn(f"路径安全检查失败: {path} - {error_msg}", self.request_id)

        return is_valid, abs_path, error_msg

    def _handle_read_request(self, query_string):
        """处理文件读取请求"""
        # 解析查询参数
        params = parse_qs(query_string)
        path = params.get('path', [''])[0]
        encoding = params.get('encoding', [''])[0] or None

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 读取文件
        content, actual_encoding, error = EncodingDetector.read_file(abs_path, encoding)

        if error:
            # 判断错误类型
            if "不存在" in error:
                self._send_json_response(404, error, None, 404)
            elif "不是文件" in error:
                self._send_json_response(400, error, None, 400)
            else:
                self._send_json_response(500, error, None, 500)
            return

        # 获取文件大小
        try:
            file_size = os.path.getsize(abs_path)
        except:
            file_size = len(content.encode(actual_encoding))

        # 返回成功响应
        data = {
            'path': path,
            'abs_path': abs_path,
            'content': content,
            'encoding': actual_encoding,
            'file_size': file_size
        }

        self._send_json_response(0, "success", data, 200)

    def _handle_write_request(self, body):
        """处理文件写入请求"""
        try:
            # 解析JSON请求体
            data = json.loads(body)
            path = data.get('path', '')
            content = data.get('content', '')
            encoding = data.get('encoding', 'utf-8')
            backup = data.get('backup', True)
        except json.JSONDecodeError:
            self._send_json_response(400, "无效的JSON格式", None, 400)
            return

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 检查路径是否是目录
        if os.path.isdir(abs_path):
            self._send_json_response(409, "路径是目录，无法写入文件", None, 409)
            return

        # 备份原文件
        backup_path = None
        if backup and os.path.exists(abs_path):
            backup_success, backup_path, backup_error = self.backup_manager.backup_file(abs_path)
            if not backup_success:
                self._send_json_response(500, f"文件备份失败: {backup_error}", None, 500)
                return

        # 确保父目录存在
        parent_dir = os.path.dirname(abs_path)
        try:
            os.makedirs(parent_dir, exist_ok=True)
        except Exception as e:
            self._send_json_response(500, f"创建父目录失败: {str(e)}", None, 500)
            return

        # 写入文件
        try:
            with open(abs_path, 'w', encoding=encoding) as f:
                f.write(content)
            write_size = len(content.encode(encoding))
        except UnicodeEncodeError:
            self._send_json_response(400, f"编码错误: 无法使用 {encoding} 编码写入内容", None, 400)
            return
        except Exception as e:
            self._send_json_response(500, f"文件写入失败: {str(e)}", None, 500)
            return

        # 返回成功响应
        data = {
            'path': path,
            'abs_path': abs_path,
            'write_size': write_size,
            'encoding': encoding
        }

        if backup_path:
            data['backup_path'] = backup_path

        self._send_json_response(0, "文件写入成功", data, 200)

    def _handle_mkdir_request(self, body):
        """处理目录创建请求"""
        try:
            # 解析JSON请求体
            data = json.loads(body)
            path = data.get('path', '')
        except json.JSONDecodeError:
            self._send_json_response(400, "无效的JSON格式", None, 400)
            return

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 检查路径是否已存在
        if os.path.exists(abs_path):
            if os.path.isfile(abs_path):
                self._send_json_response(409, "路径已存在且为文件，无法创建目录", None, 409)
                return
            else:
                # 目录已存在，返回成功
                data = {
                    'path': path,
                    'abs_path': abs_path,
                    'created': False,
                    'message': '目录已存在'
                }
                self._send_json_response(0, "目录已存在", data, 200)
                return

        # 创建目录（递归）
        try:
            os.makedirs(abs_path, exist_ok=True)
        except Exception as e:
            self._send_json_response(500, f"目录创建失败: {str(e)}", None, 500)
            return

        # 返回成功响应
        data = {
            'path': path,
            'abs_path': abs_path,
            'created': True
        }

        self._send_json_response(0, "目录创建成功", data, 200)

    def _handle_search_request(self, query_string):
        """处理文件搜索请求"""
        # 解析查询参数
        params = parse_qs(query_string)
        path = params.get('path', [''])[0]
        name_pattern = params.get('name_pattern', [''])[0]
        extension = params.get('extension', [''])[0]
        content_pattern = params.get('content_pattern', [''])[0]
        limit = int(params.get('limit', ['100'])[0])

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 检查路径是否存在
        if not os.path.exists(abs_path):
            self._send_json_response(404, "路径不存在", None, 404)
            return

        # 确保搜索的是目录
        if not os.path.isdir(abs_path):
            self._send_json_response(400, "路径不是目录", None, 400)
            return

        # 执行搜索
        results = []
        search_count = 0

        try:
            for root, dirs, files in os.walk(abs_path):
                for filename in files:
                    # 检查结果数量限制
                    if search_count >= limit:
                        break

                    filepath = os.path.join(root, filename)

                    # 按文件名/通配符搜索
                    if name_pattern and not fnmatch.fnmatch(filename, name_pattern):
                        continue

                    # 按扩展名搜索
                    if extension:
                        file_ext = os.path.splitext(filename)[1]
                        if file_ext != f'.{extension}' and file_ext != extension:
                            continue

                    # 按内容搜索
                    if content_pattern:
                        content, _, error = EncodingDetector.read_file(filepath)
                        if error:
                            continue
                        if not re.search(content_pattern, content, re.IGNORECASE | re.MULTILINE):
                            continue

                    # 添加结果
                    results.append({
                        'path': filepath,
                        'relative_path': os.path.relpath(filepath, abs_path),
                        'name': filename,
                        'size': os.path.getsize(filepath)
                    })
                    search_count += 1

                # 如果达到限制，停止搜索
                if search_count >= limit:
                    break

        except Exception as e:
            self._send_json_response(500, f"搜索失败: {str(e)}", None, 500)
            return

        # 返回成功响应
        data = {
            'path': path,
            'abs_path': abs_path,
            'count': len(results),
            'results': results
        }

        self._send_json_response(0, "搜索成功", data, 200)

    def _handle_list_request(self, query_string):
        """处理目录列表请求"""
        # 解析查询参数
        params = parse_qs(query_string)
        path = params.get('path', [''])[0]
        recursive = params.get('recursive', ['false'])[0].lower() == 'true'
        max_depth = int(params.get('max_depth', ['10'])[0])
        pattern = params.get('pattern', [''])[0]

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 检查路径是否存在
        if not os.path.exists(abs_path):
            self._send_json_response(404, "路径不存在", None, 404)
            return

        # 检查路径是否是目录
        if not os.path.isdir(abs_path):
            self._send_json_response(400, "路径不是目录", None, 400)
            return

        # 执行列表
        results = []

        try:
            if recursive:
                # 递归列表
                for root, dirs, files in os.walk(abs_path):
                    # 计算当前深度
                    current_depth = root[len(abs_path):].count(os.sep)
                    if current_depth > max_depth:
                        # 跳过更深层的目录
                        dirs.clear()
                        continue

                    # 处理目录
                    for dirname in dirs:
                        dirpath = os.path.join(root, dirname)
                        if pattern and not fnmatch.fnmatch(dirname, pattern):
                            continue

                        stat = os.stat(dirpath)
                        results.append({
                            'name': dirname,
                            'path': dirpath,
                            'relative_path': os.path.relpath(dirpath, abs_path),
                            'type': 'directory',
                            'size': 0,
                            'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            'depth': current_depth
                        })

                    # 处理文件
                    for filename in files:
                        filepath = os.path.join(root, filename)
                        if pattern and not fnmatch.fnmatch(filename, pattern):
                            continue

                        stat = os.stat(filepath)
                        results.append({
                            'name': filename,
                            'path': filepath,
                            'relative_path': os.path.relpath(filepath, abs_path),
                            'type': 'file',
                            'size': stat.st_size,
                            'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            'depth': current_depth
                        })
            else:
                # 非递归列表
                try:
                    entries = os.listdir(abs_path)
                except PermissionError:
                    self._send_json_response(403, "无权限访问该目录", None, 403)
                    return

                for entry in entries:
                    entry_path = os.path.join(abs_path, entry)
                    if pattern and not fnmatch.fnmatch(entry, pattern):
                        continue

                    try:
                        stat = os.stat(entry_path)
                        is_dir = os.path.isdir(entry_path)

                        results.append({
                            'name': entry,
                            'path': entry_path,
                            'relative_path': entry,
                            'type': 'directory' if is_dir else 'file',
                            'size': 0 if is_dir else stat.st_size,
                            'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            'depth': 0
                        })
                    except (PermissionError, OSError):
                        # 跳过无权限的文件
                        continue

        except Exception as e:
            self._send_json_response(500, f"列表获取失败: {str(e)}", None, 500)
            return

        # 返回成功响应
        data = {
            'path': path,
            'abs_path': abs_path,
            'count': len(results),
            'results': results
        }

        self._send_json_response(0, "列表获取成功", data, 200)

    def _handle_delete_request(self, body):
        """处理文件删除请求"""
        try:
            # 解析JSON请求体
            data = json.loads(body)
            path = data.get('path', '')
            backup = data.get('backup', True)
        except json.JSONDecodeError:
            self._send_json_response(400, "无效的JSON格式", None, 400)
            return

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 检查路径是否存在
        if not os.path.exists(abs_path):
            self._send_json_response(404, "文件不存在", None, 404)
            return

        # 检查路径是否是目录
        if os.path.isdir(abs_path):
            self._send_json_response(400, "不允许删除目录", None, 400)
            return

        # 备份原文件
        backup_path = None
        if backup:
            backup_success, backup_path, backup_error = self.backup_manager.backup_file(abs_path)
            if not backup_success:
                self._send_json_response(500, f"文件备份失败: {backup_error}", None, 500)
                return

        # 删除文件
        try:
            os.remove(abs_path)
        except PermissionError:
            self._send_json_response(403, "无权限删除文件", None, 403)
            return
        except Exception as e:
            self._send_json_response(500, f"文件删除失败: {str(e)}", None, 500)
            return

        # 返回成功响应
        data = {
            'path': path,
            'abs_path': abs_path,
            'deleted': True
        }

        if backup_path:
            data['backup_path'] = backup_path

        self._send_json_response(0, "文件删除成功", data, 200)

    def _handle_info_request(self, query_string):
        """处理文件信息查询请求"""
        # 解析查询参数
        params = parse_qs(query_string)
        path = params.get('path', [''])[0]

        # 验证路径
        is_valid, abs_path, error_msg = self._validate_and_get_path(path)
        if not is_valid:
            self._send_json_response(403, error_msg, None, 403)
            return

        # 检查路径是否存在
        if not os.path.exists(abs_path):
            self._send_json_response(404, "路径不存在", None, 404)
            return

        # 获取文件/目录信息
        try:
            stat = os.stat(abs_path)
            is_dir = os.path.isdir(abs_path)
            is_file = os.path.isfile(abs_path)

            # 获取文件名和扩展名
            filename = os.path.basename(abs_path)
            extension = os.path.splitext(filename)[1]

            data = {
                'path': path,
                'abs_path': abs_path,
                'name': filename,
                'type': 'directory' if is_dir else 'file',
                'extension': extension if not is_dir else '',
                'size': 0 if is_dir else stat.st_size,
                'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'accessed_time': datetime.fromtimestamp(stat.st_atime).isoformat()
            }

            self._send_json_response(0, "信息获取成功", data, 200)

        except PermissionError:
            self._send_json_response(403, "无权限访问该路径", None, 403)
        except Exception as e:
            self._send_json_response(500, f"信息获取失败: {str(e)}", None, 500)


# ==================== 主程序 ====================

def get_local_ip():
    """获取本机IP地址"""
    try:
        # 创建UDP套接字连接到公网DNS，获取本地IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('8.8.8.8', 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except:
        return '127.0.0.1'

def get_all_local_ips():
    """获取所有本地IP地址"""
    ips = []
    try:
        hostname = socket.gethostname()
        addr_infos = socket.getaddrinfo(hostname, None)

        for addr in addr_infos:
            ip = addr[4][0]
            if ip not in ips and not ip.startswith('127.') and ':' not in ip:  # 排除IPv6
                ips.append(ip)
    except:
        pass

    if not ips:
        ips.append('127.0.0.1')

    return ips

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Web Agent Local File Bridge')
    parser.add_argument('--config', '-c', type=str, help='配置文件路径')

    args = parser.parse_args()

    # 加载配置
    config = Config(args.config)

    # 初始化日志系统
    logger = Logger(config)

    # 初始化限流器
    rate_limit = config.getint('security', 'rate_limit', 600)
    rate_limiter = RateLimiter(rate_limit)

    # 初始化路径安全引擎
    path_security = PathSecurityEngine(config, logger)

    # 初始化备份管理器
    backup_manager = BackupManager(config, logger)

    # 设置处理器类变量
    FileBridgeHandler.config = config
    FileBridgeHandler.logger = logger
    FileBridgeHandler.rate_limiter = rate_limiter
    FileBridgeHandler.path_security = path_security
    FileBridgeHandler.backup_manager = backup_manager

    # 获取服务配置
    host = config.get('server', 'host', '0.0.0.0')
    preferred_port = config.getint('server', 'port', 8080)

    # 查找可用端口
    port_manager = PortManager(preferred_port, preferred_port + 10)
    port = port_manager.find_available_port(preferred_port)

    # 创建HTTP服务器
    server = HTTPServer((host, port), FileBridgeHandler)

    # 打印启动信息
    print("\n" + "="*60)
    print("Web Agent Local File Bridge 服务启动成功!")
    print("="*60)
    print(f"监听地址: {host}:{port}")
    print(f"\n可用访问地址:")
    local_ip = get_local_ip()
    print(f"  - http://localhost:{port}")
    print(f"  - http://127.0.0.1:{port}")
    if local_ip != '127.0.0.1':
        print(f"  - http://{local_ip}:{port}")

    all_ips = get_all_local_ips()
    for ip in all_ips:
        if ip != local_ip and ip != '127.0.0.1':
            print(f"  - http://{ip}:{port}")

    # 打印白名单目录
    white_list_dirs = config.getlist('security', 'white_list_dirs')
    print(f"\n白名单目录:")
    if white_list_dirs:
        for d in white_list_dirs:
            print(f"  - {d}")
    else:
        print("  (未配置白名单目录，请在config.ini中配置)")

    print(f"\n限流设置: 每IP每分钟最多{rate_limit}次请求")

    # 打印可用API端点
    print(f"\n可用API端点:")
    print(f"  - GET  /read        - 读取文件")
    print(f"  - POST /write       - 写入文件")
    print(f"  - POST /mkdir       - 创建目录")
    print(f"  - GET  /search      - 搜索文件")
    print(f"  - GET  /list        - 列出目录")
    print(f"  - POST /delete      - 删除文件")
    print(f"  - GET  /info        - 查询文件信息")
    print(f"  - GET  /health      - 健康检查")

    print("="*60)
    print("按 Ctrl+C 停止服务\n")

    logger.info(f"服务启动于 {host}:{port}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n正在停止服务...")
        logger.info("服务停止")
        server.shutdown()
        print("服务已停止")

if __name__ == '__main__':
    main()
