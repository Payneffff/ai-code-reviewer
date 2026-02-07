"""
报告和定时任务路由

提供代码报告生成和定时调度功能，支持日报/周报/月报
"""
import os
import atexit
import json
from datetime import datetime
from typing import Dict, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import APIRouter, HTTPException, status

from src.database.factory import DatabaseFactory
from src.entity.report_entity import ReportEntity, ReportConfig
from src.service.report_service import ReportService
from src.utils.report_generator import ReportGenerator
from src.utils.log import logger

router = APIRouter()

_scheduler = None  # 全局调度器实例


def _parse_data_sources(env_value: str) -> list:
    """解析数据来源配置"""
    if not env_value:
        return ['mr', 'push', 'issues', 'quality']
    return [s.strip() for s in env_value.split(',') if s.strip()]


def _get_report_config(report_type: str) -> Dict:
    """
    从环境变量读取报告配置

    Args:
        report_type: 报告类型

    Returns:
        Dict: 配置信息
    """
    type_upper = report_type.upper()

    # 检查是否启用
    enabled = os.environ.get(f'REPORT_{type_upper}_ENABLED', '0') == '1'

    # 读取 crontab 表达式
    crontab = os.environ.get(
        f'REPORT_{type_upper}_CRONTAB',
        ''  # 默认值，根据类型设置
    )

    # 如果没有配置，使用默认值
    if not crontab:
        if report_type == ReportConfig.TYPE_DAILY:
            crontab = '0 18 * * 1-5'  # 工作日 18:00
        elif report_type == ReportConfig.TYPE_WEEKLY:
            crontab = '0 17 * * 5'  # 周五 17:00
        elif report_type == ReportConfig.TYPE_MONTHLY:
            crontab = '0 16 28-31 * *'  # 每月最后几天 16:00

    # 读取数据来源
    data_sources_str = os.environ.get(
        f'REPORT_{type_upper}_DATA_SOURCES',
        'mr,push,issues,quality'
    )
    data_sources = _parse_data_sources(data_sources_str)

    return {
        'enabled': enabled,
        'crontab': crontab,
        'data_sources': data_sources
    }


def generate_report(report_type: str) -> Dict:
    """
    生成指定类型的报告

    Args:
        report_type: 报告类型

    Returns:
        Dict: 报告信息
    """
    logger.info(f"开始生成 {report_type} 报告")

    try:
        # 获取配置
        config = _get_report_config(report_type)

        # 初始化服务
        report_service = ReportService()
        generator = ReportGenerator()
        db = DatabaseFactory.create_database()

        # 获取时间范围
        start_time, end_time = report_service.get_time_range(report_type)

        # 收集数据
        data = report_service.collect_report_data(
            report_type=report_type,
            start_time=start_time,
            end_time=end_time,
            data_sources=config['data_sources']
        )

        # 生成报告内容
        report_content = generator.generate(data)

        # 生成报告标题
        title = generator._generate_title(report_type, start_time, end_time)

        # 生成摘要（JSON）
        summary = json.dumps({
            'mr_count': data.get('mr_data', {}).get('total_count', 0),
            'push_count': data.get('push_data', {}).get('total_count', 0),
            'issues_count': data.get('issues_data', {}).get('total_count', 0),
            'quality_score': data.get('quality_data', {}).get('overall_score', 0)
        }, ensure_ascii=False)

        # 创建报告实体
        report_entity = ReportEntity(
            id=None,
            report_type=report_type,
            report_title=title,
            report_content=report_content,
            start_time=start_time,
            end_time=end_time,
            generated_at=int(datetime.now().timestamp()),
            summary=summary
        )

        # 保存到数据库
        report_id = db.insert_report_record(report_entity)

        # 导出文件（如果启用）
        export_enabled = os.environ.get('REPORT_EXPORT_FILE_ENABLED', '1') == '1'
        if export_enabled:
            file_path = _export_report_to_file(report_entity)
            # 更新文件路径（可选，这里暂不更新数据库）

        logger.info(f"{report_type} 报告生成成功，ID: {report_id}")

        return {
            'success': True,
            'report_id': report_id,
            'report_type': report_type,
            'title': title,
            'message': f'{ReportConfig.get_type_label(report_type)}生成成功'
        }

    except Exception as e:
        logger.error(f"生成 {report_type} 报告失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            'success': False,
            'report_type': report_type,
            'error': str(e)
        }


def _export_report_to_file(report_entity: ReportEntity) -> Optional[str]:
    """
    导出报告为 Markdown 文件

    Args:
        report_entity: 报告实体

    Returns:
        Optional[str]: 文件路径，失败返回 None
    """
    try:
        # 获取输出目录
        output_dir = os.environ.get('REPORT_OUTPUT_DIR', 'reports')
        os.makedirs(output_dir, exist_ok=True)

        # 生成文件名
        date_str = datetime.fromtimestamp(report_entity.start_time).strftime('%Y%m%d')
        filename = f"{report_entity.report_type}_{date_str}.md"
        file_path = os.path.join(output_dir, filename)

        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(report_entity.report_content)

        logger.info(f"报告已导出到: {file_path}")
        return file_path

    except Exception as e:
        logger.error(f"导出报告文件失败: {e}")
        return None


# ==================== API 路由 ====================

@router.get("/review/daily_report", include_in_schema=False)
async def daily_report():
    """
    生成并发送每日代码日报

    注意：此端点保留以保持向后兼容，建议使用 /api/reports/generate
    """
    result = generate_report(ReportConfig.TYPE_DAILY)

    if result['success']:
        return {'message': result['message']}
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate daily report: {result.get('error')}"
        )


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

    支持多个独立的报告任务（日报/周报/月报）

    返回:
        bool: True 表示调度器启动成功，False 表示未启动或失败
    """
    global _scheduler

    # 检查是否启用定时任务
    enabled = os.environ.get('REPORT_TYPES_ENABLED', '')
    if not enabled:
        logger.info("定时任务已禁用 (REPORT_TYPES_ENABLED 为空)")
        return False

    try:
        _scheduler = BackgroundScheduler()

        # 支持的报告类型
        report_types = [
            ReportConfig.TYPE_DAILY,
            ReportConfig.TYPE_WEEKLY,
            ReportConfig.TYPE_MONTHLY
        ]

        # 从环境变量读取启用的报告类型
        enabled_types = [t.strip() for t in enabled.split(',') if t.strip()]

        jobs_added = 0

        for report_type in report_types:
            if report_type not in enabled_types:
                continue

            # 获取配置
            config = _get_report_config(report_type)

            if not config['enabled']:
                logger.info(f"{ReportConfig.get_type_label(report_type)}任务已禁用")
                continue

            # 验证和解析 crontab 表达式
            crontab_expression = config['crontab']
            cron_parts = crontab_expression.split()

            if len(cron_parts) != 5:
                logger.error(f"无效的 crontab 表达式 '{crontab_expression}'，期望 5 部分，实际 {len(cron_parts)}")
                continue

            cron_minute, cron_hour, cron_day, cron_month, cron_day_of_week = cron_parts

            # 创建同步包装函数
            def sync_report_generator(rt=report_type):
                """将异步函数包装成同步函数"""
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                loop.run_until_complete(lambda: generate_report(rt))

            # 添加任务
            _scheduler.add_job(
                sync_report_generator,
                trigger=CronTrigger(
                    minute=cron_minute,
                    hour=cron_hour,
                    day=cron_day,
                    month=cron_month,
                    day_of_week=cron_day_of_week
                ),
                id=f'report_{report_type}',
                name=f"{ReportConfig.get_type_label(report_type)}生成任务"
            )

            jobs_added += 1
            logger.info(f"已添加 {ReportConfig.get_type_label(report_type)}任务: {cron_minute} {cron_hour} {cron_day} {cron_month} {cron_day_of_week}")

        if jobs_added == 0:
            logger.warning("没有启用任何报告任务，调度器不会启动")
            return False

        # 启动调度器
        _scheduler.start()
        logger.info(f"调度器启动成功，共 {jobs_added} 个任务")

        # 注册退出时关闭调度器
        atexit.register(lambda: _scheduler.shutdown())
        return True

    except Exception as e:
        logger.error(f"设置调度器失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False
