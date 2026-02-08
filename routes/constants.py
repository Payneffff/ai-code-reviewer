"""
API 路由常量定义

用于统一管理路由中的魔法数字，提高代码可维护性
"""

# ==================== 分页常量 ====================
DEFAULT_PAGE_SIZE = 20  # 默认每页大小
MAX_PAGE_SIZE = 100  # 最大每页大小
MIN_PAGE_SIZE = 1  # 最小每页大小

# ==================== 时间范围常量 ====================
ONE_WEEK_DAYS = 7  # 一周天数
ONE_MONTH_DAYS = 30  # 一个月天数
THREE_MONTHS_DAYS = 90  # 三个月天数
DEFAULT_DAYS = 30  # 默认统计天数
MAX_DAYS = 365  # 最大统计天数（一年）
MIN_DAYS = 1  # 最小统计天数

# ==================== 数据限制常量 ====================
UNLIMITED = 10000  # 用于获取所有数据的限制值（技术上限）
TREND_UNLIMITED = 100000  # 趋势分析数据限制
DEFAULT_LIMIT = 10  # 默认返回数量限制
MAX_LIMIT = 100  # 最大返回数量限制

# ==================== 报告相关常量 ====================
SUMMARY_TRUNCATE_LENGTH = 200  # 摘要最大长度

# ==================== 文件相关常量 ====================
MAX_FILE_SIZE_MB = 10  # 最大文件大小（MB）
MAX_FILE_PATH_LENGTH = 500  # 文件路径最大长度

# ==================== 质量评分常量 ====================
MIN_SCORE = 0  # 最小评分
MAX_SCORE = 100  # 最大评分
EXCELLENT_SCORE_THRESHOLD = 90  # 优秀评分阈值
GOOD_SCORE_THRESHOLD = 80  # 良好评分阈值
PASS_SCORE_THRESHOLD = 60  # 及格评分阈值

# ==================== 质量分析常量 ====================
DEFAULT_DAILY_COMMIT_RATE = 10  # 默认每天提交次数（用于估算覆盖率）
