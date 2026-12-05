from enum import Enum


class TextMessageType(Enum):
    """Enum các loại tin nhắn"""
    HELLO = "hello"
    ABORT = "abort"
    LISTEN = "listen"
    IOT = "iot"
    MCP = "mcp"
    SERVER = "server"
    PING = "ping"
