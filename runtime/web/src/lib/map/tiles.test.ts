import { mapTileStatus, siblingTileUpstream, tencentTmsY, tileBytesLookLikeImage, tileUpstream } from './tiles';

describe('国内地图瓦片', () => {
    it('未配置密钥时关闭，返回值不含密钥', () => {
        const status = mapTileStatus({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'tianditu', TIANDITU_KEY: '' });
        expect(status).toEqual({ enabled: false, reason: 'key-unset', provider: 'tianditu' });
        expect(JSON.stringify(status)).not.toContain('secret');
        expect(tileUpstream({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'tianditu', TIANDITU_KEY: '' }, 4, 1, 1)).toBeNull();
    });

    it('天地图地址只在服务端拼密钥', () => {
        const env = { APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'tianditu', TIANDITU_KEY: 'secret-key' };
        expect(JSON.stringify(mapTileStatus(env))).not.toContain('secret-key');
        const url = tileUpstream(env, 4, 12, 6);
        expect(url).toContain('tianditu.gov.cn');
        expect(url).toContain('tk=secret-key');
        expect(tileUpstream(env, 99, 1, 1)).toBeNull();
    });

    it('未指定提供商时默认腾讯，密钥不出现在状态或瓦片地址里', () => {
        const missing = mapTileStatus({ APP_EDITION: 'cn', TENCENT_MAP_KEY: '' });
        expect(missing).toEqual({ enabled: false, reason: 'key-unset', provider: 'tencent' });
        const env = { APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'tencent', TENCENT_MAP_KEY: 'tencent-secret' };
        expect(mapTileStatus(env)).toEqual({ enabled: true, provider: 'tencent', reason: '', scheme: 'tms', tms: true });
        expect(JSON.stringify(mapTileStatus(env))).not.toContain('tencent-secret');
        const url = tileUpstream(env, 5, 26, 12);
        expect(url).toContain('map.gtimg.com');
        expect(url).toContain('y=19');
        expect(url).not.toContain('y=12');
        expect(url).not.toContain('tencent-secret');
        expect(url).not.toContain('key=');
        const next = siblingTileUpstream(url || '');
        expect(next).toContain('map.gtimg.com');
        expect(next).not.toBe(url);
    });

    it('腾讯瓦片把 XYZ 的 y 翻成 TMS，北京上海苏州落在北半球', () => {
        expect(tencentTmsY(6, 24)).toBe(39);
        const env = { APP_EDITION: 'cn', TENCENT_MAP_KEY: 'tencent-secret' };
        const beijing = tileUpstream(env, 6, 52, 24);
        const shanghai = tileUpstream(env, 6, 53, 26);
        const suzhou = tileUpstream(env, 6, 53, 26);
        expect(beijing).toContain('y=39');
        expect(shanghai).toContain('y=37');
        expect(suzhou).toContain('y=37');
        expect(beijing).not.toContain('y=24');
        const amap = tileUpstream({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'amap', GAODE_MAP_KEY: 'gaode-secret' }, 6, 52, 24);
        expect(amap).toContain('y=24');
        const tianditu = tileUpstream({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'tianditu', TIANDITU_KEY: 'secret-key' }, 6, 52, 24);
        expect(tianditu).toContain('TILEROW=24');
    });

    it('高德瓦片只在配了密钥时开启，地址里不带密钥', () => {
        const missing = mapTileStatus({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'amap', GAODE_MAP_KEY: '' });
        expect(missing).toEqual({ enabled: false, reason: 'key-unset', provider: 'amap' });
        const env = { APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'gaode', GAODE_MAP_KEY: 'gaode-secret' };
        expect(mapTileStatus(env)).toEqual({ enabled: true, provider: 'amap', reason: '', scheme: 'xyz', tms: false });
        const url = tileUpstream(env, 5, 26, 12);
        expect(url).toContain('autonavi.com');
        expect(url).not.toContain('gaode-secret');
        expect(url).not.toContain('key=');
        expect(JSON.stringify(mapTileStatus(env))).not.toContain('gaode-secret');
    });

    it('拒绝 OpenStreetMap 地址', () => {
        const status = mapTileStatus({
            APP_EDITION: 'cn',
            MAP_TILE_PROVIDER: 'tianditu',
            TIANDITU_KEY: 'secret-key',
            MAP_TILE_URL: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        });
        expect(status.reason).toBe('osm-blocked');
    });

    it('502 时只换同一服务商的下一台主机', () => {
        const gaode = tileUpstream({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'gaode', GAODE_MAP_KEY: 'secret' }, 4, 12, 6);
        const nextGaode = siblingTileUpstream(gaode || '');
        expect(nextGaode).toContain('autonavi.com');
        expect(nextGaode).not.toBe(gaode);
        expect(nextGaode).not.toContain('secret');
        const tianditu = tileUpstream({ APP_EDITION: 'cn', MAP_TILE_PROVIDER: 'tianditu', TIANDITU_KEY: 'secret-key' }, 4, 12, 6);
        const nextTianditu = siblingTileUpstream(tianditu || '');
        expect(nextTianditu).toContain('tianditu.gov.cn');
        expect(nextTianditu).toContain('tk=secret-key');
        expect(nextTianditu).not.toBe(tianditu);
        const png = Uint8Array.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, ...Array.from({ length: 40 }, () => 2)]);
        expect(tileBytesLookLikeImage('image/png', png)).toBe(true);
        expect(tileBytesLookLikeImage('text/html', new TextEncoder().encode('<html>no tile</html>'))).toBe(false);
    });
});
