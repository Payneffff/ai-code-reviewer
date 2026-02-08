"""
报告管理 API 路由

提供报告列表、详情、生成和下载功能
"""
import os
import json
from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, status, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.database.factory import DatabaseFactory
from src.entity.report_entity import ReportConfig
from routes.daily_report import generate_report
from src.utils.log import logger
from src.utils.exceptions import (
    DatabaseError, RecordNotFoundError, ValidationError,
from src.utils.time_formatter import format_timestamp
    AuthenticationError, GitPlatformError, ReviewError, ConfigurationError
)
from src.utils.error_handler import handle_exception
from routes.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, MIN_PAGE_SIZE

router = APIRouter()


# ==================== 请求/响应模型 ====================

class GenerateReportRequest(BaseModel):
    """生成报告请求"""
    report_type: str  # daily/weekly/monthly


class ReportListResponse(BaseModel):
    """报告列表响应"""
    reports: list
    total: int
    page: int
    page_size: int


# ==================== API 端点 ====================

@router.get("/api/reports", response_model=ReportListResponse)
async def get_reports(
    report_type: Optional[str] = Query(None, description="报告类型过滤"),
    start_date: Optional[str] = Query(None, description="开始日期 (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="结束日期 (YYYY-MM-DD)"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="每页数量")
):
    """
    获取报告列表

    支持按报告类型、时间范围筛选和分页
    """
    try:
        db = DatabaseFactory.create_database()

        # 解析时间范围
        start_time_gte = None
        start_time_lte = None

        if start_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                start_time_gte = int(start_dt.timestamp())
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="开始日期格式错误，应为 YYYY-MM-DD"
                )

        if end_date:
            try:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                end_dt = end_dt.replace(hour=23, minute=59, second=59)
                start_time_lte = int(end_dt.timestamp())
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="结束日期格式错误，应为 YYYY-MM-DD"
                )

        # 计算偏移量
        offset = (page - 1) * page_size

        # 查询报告列表
        df, total = db.get_report_records(
            report_type=report_type,
            start_time_gte=start_time_gte,
            start_time_lte=start_time_lte,
            limit=page_size,
            offset=offset
        )

        # 转换为列表
        reports = []
        for _, row in df.iterrows():
            reports.append({
                'id': int(row['id']),
                'report_type': row['report_type'],
                'report_title': row['report_title'],
                'start_time': int(row['start_time']),
                'end_time': int(row['end_time']),
                'generated_at': int(row['generated_at']),
                'summary': row.get('summary'),
                'file_path': row.get('file_path'),
                'status': row.get('status', 'completed')
            })

        return ReportListResponse(
            reports=reports,
            total=total,
            page=page,
            page_size=page_size
        )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取报告列表")
    except Exception as e:
        logger.error(f"获取报告列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取报告列表失败"
        )


@router.get("/api/reports/{report_id}")
async def get_report_detail(report_id: int):
    """
    获取单个报告详情

    返回完整的报告内容（Markdown）
    """
    try:
        db = DatabaseFactory.create_database()

        report = db.get_report_record(report_id)

        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"报告 ID {report_id} 不存在"
            )

        # 解析 summary JSON
        summary_dict = None
        if report.get('summary'):
            try:
                summary_dict = json.loads(report['summary'])
            except json.JSONDecodeError as e:
                logger.warning(f"解析摘要 JSON 失败 (报告ID: {report.get('id')}): {e}")

        return {
            'id': report['id'],
            'report_type': report['report_type'],
            'report_title': report['report_title'],
            'report_content': report['report_content'],
            'start_time': report['start_time'],
            'end_time': report['end_time'],
            'generated_at': report['generated_at'],
            'summary': summary_dict,
            'file_path': report.get('file_path'),
            'status': report.get('status', 'completed')
        }

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取报告详情")
    except Exception as e:
        logger.error(f"获取报告详情失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取报告详情失败"
        )


@router.post("/api/reports/generate")
async def generate_report_api(request: GenerateReportRequest):
    """
    手动生成报告

    支持生成日报、周报、月报
    """
    try:
        # 验证报告类型
        if not ReportConfig.is_valid_type(request.report_type):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的报告类型: {request.report_type}，支持的类型: daily, weekly, monthly"
            )

        # 生成报告
        result = generate_report(request.report_type)

        if result['success']:
            return {
                'success': True,
                'report_id': result['report_id'],
                'message': result['message'],
                'report_type': result['report_type'],
                'title': result['title']
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"生成报告失败: {result.get('error', '未知错误')}"
            )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "生成报告")
    except Exception as e:
        logger.error(f"生成报告失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="生成报告失败"
        )


@router.get("/api/reports/{report_id}/download")
async def download_report(report_id: int):
    """
    下载报告文件

    返回 Markdown 格式的报告文件
    """
    try:
        db = DatabaseFactory.create_database()

        report = db.get_report_record(report_id)

        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"报告 ID {report_id} 不存在"
            )

        # 如果有导出的文件，直接返回
        if report.get('file_path') and os.path.exists(report['file_path']):
            filename = os.path.basename(report['file_path'])
            return FileResponse(
                path=report['file_path'],
                filename=filename,
                media_type='text/markdown'
            )

        # 如果没有导出文件，临时生成并返回
        output_dir = os.environ.get('REPORT_OUTPUT_DIR', 'reports')
        os.makedirs(output_dir, exist_ok=True)

        date_str = format_timestamp(report['start_time'], 'filename')
        filename = f"{report['report_type']}_{date_str}.md"
        file_path = os.path.join(output_dir, filename)

        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(report['report_content'])

        return FileResponse(
            path=file_path,
            filename=filename,
            media_type='text/markdown'
        )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "下载报告")
    except Exception as e:
        logger.error(f"下载报告失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="下载报告失败"
        )


@router.get("/api/reports/latest/{report_type}")
async def get_latest_report(report_type: str):
    """
    获取指定类型的最新报告摘要

    用于 Dashboard 显示
    """
    try:
        # 验证报告类型
        if not ReportConfig.is_valid_type(report_type):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的报告类型: {report_type}"
            )

        db = DatabaseFactory.create_database()

        report = db.get_latest_report(report_type)

        if not report:
            return {
                'report_type': report_type,
                'exists': False,
                'message': f"暂无{ReportConfig.get_type_label(report_type)}数据"
            }

        # 解析 summary
        summary_dict = {}
        if report.get('summary'):
            try:
                import json
                summary_dict = json.loads(report['summary'])
            except:
                pass

        return {
            'report_type': report_type,
            'exists': True,
            'id': report['id'],
            'report_title': report['report_title'],
            'generated_at': report['generated_at'],
            'summary': summary_dict
        }

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取最新报告")
    except Exception as e:
        logger.error(f"获取最新报告失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取最新报告失败"
        )
