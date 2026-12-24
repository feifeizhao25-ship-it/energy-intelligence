import { NextRequest, NextResponse } from 'next/server';
import { reverseGeocode, isLocationProviderError } from '@/lib/api/location-provider';
import { sitePickFromReverse } from '@/lib/api/tencent-map';
import { enforceRateLimit, PUBLIC_RULES } from '@/lib/security/rate-limit';
import { buildSiteAssessment, buildSiteAssessments, type SiteAssessmentInput } from '@/lib/resource/site-assessment';

async function enrich(point: SiteAssessmentInput): Promise<SiteAssessmentInput> {
    if (point.province || point.city) return point;
    try {
        const reverse = await reverseGeocode(point.lat, point.lng) as {
            formatted_address?: string;
            addressComponent?: { province?: string; city?: string; district?: string };
        } | null;
        const pick = sitePickFromReverse(reverse, point.lat, point.lng);
        return { ...point, province: pick.province, city: pick.city, name: point.name || pick.formattedAddress };
    } catch (error) {
        if (isLocationProviderError(error)) return point;
        return point;
    }
}

export async function POST(request: NextRequest) {
    const limited = await enforceRateLimit(request, PUBLIC_RULES.resource);
    if (limited) return limited;
    const body = await request.json().catch(() => null);
    try {
        if (Array.isArray(body?.points)) {
            const points = [];
            for (const raw of body.points.slice(0, 10)) {
                points.push(await enrich({
                    lat: Number(raw?.lat),
                    lng: Number(raw?.lng),
                    name: typeof raw?.name === 'string' ? raw.name : '',
                    province: typeof raw?.province === 'string' ? raw.province : '',
                    city: typeof raw?.city === 'string' ? raw.city : '',
                }));
            }
            return NextResponse.json({ success: true, data: buildSiteAssessments(points) });
        }
        const point = await enrich({
            lat: Number(body?.lat),
            lng: Number(body?.lng),
            name: typeof body?.name === 'string' ? body.name : '',
            province: typeof body?.province === 'string' ? body.province : '',
            city: typeof body?.city === 'string' ? body.city : '',
        });
        return NextResponse.json({ success: true, data: buildSiteAssessment(point) });
    } catch (error) {
        const known = error instanceof Error && /经纬度|选点|对比/.test(error.message) ? error.message : '选址初评没有完成';
        return NextResponse.json({ error: known }, { status: 400 });
    }
}
