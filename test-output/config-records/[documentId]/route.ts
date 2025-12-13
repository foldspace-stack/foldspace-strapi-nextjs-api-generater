import { NextResponse } from 'next/server'
import { entryClient } from '../client'

/**
 * 获取单个config-records详情
 * @param request HTTP请求对象
 * @param params URL参数，包含documentId
 * @returns 返回config-records详情数据或错误信息
 */
export async function GET(
  request: Request,
  { params }: { params: { documentId: string } },
) {
  const { documentId } = await params
  const data = await entryClient.findOne(documentId)
  // URL to redirect to after sign in process completes
  return NextResponse.json(data)
}

export async function PUT(
  request: Request,
  { params }: { params: { documentId: string } },
) {
  const { documentId } = await params
  const requestData = await request.json()
  
  const data = await entryClient.update(documentId, requestData)
  return NextResponse.json(data)
}