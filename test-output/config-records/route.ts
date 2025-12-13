import { NextResponse } from 'next/server'
import { entryClient } from './client'

/**
 * 获取config-records列表
 * @param request HTTP请求对象，支持分页参数
 * @returns 返回config-records列表数据或错误信息
 */
export async function GET(request: Request) {
  const { searchParams } = new URL(request.url)
  const safeSearchParams = searchParams || {}
  // Get pagination parameters with defaults
  const page = parseInt(safeSearchParams.get('page') || '1', 10)
  const pageSize = parseInt(safeSearchParams.get('pageSize') || '10', 10)

  const queryParams = {
    filters: {},
    sort: { createdAt: 'desc' },
    pagination: { page: page, pageSize: pageSize },
  }

  const data = await entryClient.find(queryParams)
  return NextResponse.json(data)
}

/**
 * 创建新的config-records记录
 * @param request HTTP请求对象，包含创建数据
 * @returns 返回创建结果或错误信息
 */
export async function POST(request: Request) {
  const requestData = await request.json()
  const data = await entryClient.create(requestData)
  return NextResponse.json({ data, error: null })
}