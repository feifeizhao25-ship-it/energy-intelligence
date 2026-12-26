import { NextResponse } from 'next/server';
import { resourceLayerCatalog } from '@/lib/map/resource-layers';

export async function GET() {
    return NextResponse.json({ success: true, data: resourceLayerCatalog() });
}
