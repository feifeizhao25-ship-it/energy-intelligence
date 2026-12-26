import { layerColor, nearestLayerPoint, resourceLayerCatalog, RESOURCE_LAYER_SURVEY_NOTE } from './resource-layers';

describe('辐照与风速资源图层', () => {
    it('只用省级离线样本，并标明非现场勘测', () => {
        const catalog = resourceLayerCatalog();
        expect(catalog.points.length).toBeGreaterThanOrEqual(31);
        expect(catalog.survey).toBe(false);
        expect(catalog.surveyNote).toBe(RESOURCE_LAYER_SURVEY_NOTE);
        expect(catalog.source).toContain('NASA POWER');
        expect(catalog.gridConnection.message).toBe('暂无合规数据源');
        expect(catalog.landUse.message).toBe('暂无合规数据源');
        const beijing = catalog.points.find((point) => point.province === '北京');
        expect(beijing?.ghiAnnual).toBeGreaterThan(0);
        expect(beijing?.meanWind100m).toBeGreaterThan(0);
    });

    it('最近样本站给出球面距离，颜色随样本高低变化', () => {
        const nearest = nearestLayerPoint(32.06, 118.79);
        expect(nearest?.distanceKm).toBeGreaterThanOrEqual(0);
        expect(layerColor(1800, 1200, 2000)).not.toBe(layerColor(1200, 1200, 2000));
    });
});
