"""
日报和定时任务路由

提供代码日报生成和定时调度功能
"""
import json
import os
import atexit
from datetime import datetime
from typing import Dict

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import APIRouter, HTTPException, status

from src.service.review_service import ReviewService
from src.utils.messaging import notifier
from src.utils.log import logger
from src.utils.reporter import Reporter

router = APIRouter()

push_review_enabled = os.environ.get('PUSH_REVIEW_ENABLED', '0') == '1'
_scheduler = None  # 全局调度器实例


@router.get("/review/daily_report", include_in_schema=False)
async def daily_report():
    """生成并发送每日代码日报"""
    # 获取当前日期0点和23点59分59秒的时间戳
    start_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    end_time = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0).timestamp()

    try:
        if push_review_enabled:
            df, _ = ReviewService().get_push_review_logs(updated_at_gte=start_time, updated_at_lte=end_time)
        else:
            df, _ = ReviewService().get_mr_review_logs(updated_at_gte=start_time, updated_at_lte=end_time)

        if df.empty:
            logger.info("No data to process.")
            return {'message': 'No data to process.'}

        # 去重：基于 (author, message) 组合
        df_unique = df.drop_duplicates(subset=["author", "commit_messages"])
        # 按照 author 排序
        df_sorted = df_unique.sort_values(by="author")
        # 转换为适合生成日报的格式
        commits = df_sorted.to_dict(orient="records")
        # 生成日报内容
        report_txt = Reporter().generate_report(json.dumps(commits))
        # 发送钉钉通知
        notifier.send_notification(content=report_txt, msg_type="markdown", title="代码提交日报")

        # 返回生成的日报内容
        return report_txt

    except Exception as e:
        logger.error(f"Failed to generate daily report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate daily report: {e}"
        )


def setup_scheduler():
    """
    配置并启动定时任务调度器

    在 app_fastapi.py 的 lifespan 中调用此函数

    返回:
        bool: True 表示调度器启动成功，False 表示未启动或失败
    """
    global _scheduler

    # 检查是否启用定时任务
    enabled = os.environ.get('ENABLE_DAILY_REPORT', '1') == '1'
    if not enabled:
        logger.info("定时任务已禁用 (ENABLE_DAILY_REPORT=0)")
        return False

    try:
        _scheduler = BackgroundScheduler()
        crontab_expression = os.getenv('REPORT_CRONTAB_EXPRESSION', '0 18 * * 1-5')

        # 验证和解析 crontab 表达式
        cron_parts = crontab_expression.split()
        if len(cron_parts) != 5:
            logger.error(f"Invalid crontab expression '{crontab_expression}'. Expected 5 parts, got {len(cron_parts)}.")
            logger.error("Crontab format: 'minute hour day month day_of_week'")
            logger.error("Example: '0 18 * * 1-5' means 6:00 PM on weekdays")
            logger.error("Scheduler will NOT be started. Using default expression: '0 18 * * 1-5'")
            cron_parts = '0 18 * * 1-5'.split()

        cron_minute, cron_hour, cron_day, cron_month, cron_day_of_week = cron_parts

        # 验证每个部分是否为有效值
        valid_parts = all([
            cron_minute != '*',
            cron_hour != '*',
            cron_day != '*',
            cron_month != '*',
            cron_day_of_week != '*'
        ])

        if not valid_parts:
            logger.warning(f"Crontab expression contains wildcards: '{crontab_expression}'. This is allowed but may cause frequent executions.")

        # Schedule the task based on the crontab expression
        # 注意：需要将异步函数包装成同步函数
        def sync_daily_report():
            import asyncio
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            loop.run_until_complete(daily_report())

        _scheduler.add_job(
            sync_daily_report,
            trigger=CronTrigger(
                minute=cron_minute,
                hour=cron_hour,
                day=cron_day,
                month=cron_month,
                day_of_week=cron_day_of_week
            )
        )

        # Start the scheduler
        _scheduler.start()
        logger.info("Scheduler started successfully.")
        logger.info(f"Crontab schedule: {cron_minute} {cron_hour} {cron_day} {cron_month} {cron_day_of_week}")

        # Shut down the scheduler when exiting the app
        atexit.register(lambda: _scheduler.shutdown())
        return True

    except ValueError as e:
        logger.error(f"Invalid crontab expression format: {e}")
        logger.error(f"REPORT_CRONTAB_EXPRESSION: {crontab_expression}")
        logger.error("Scheduler will NOT be started due to invalid crontab format.")
        return False
    except Exception as e:
        logger.error(f"Error setting up scheduler: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False
