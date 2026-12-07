export type BackendResource = {
    ghi: number | null;
    dni: number | null;
    score: number | null;
    meanSpeed: number | null;
    grade: string | null;
    avgTemperature: number | null;
};

function numOf(json: Record<string, unknown>, keys: string[]): number | null {
    for (const key of keys) {
        const value = json[key];
        if (typeof value === 'number' && Number.isFinite(value)) return value;
    }
    return null;
}

/** 与手机端同一份后端字段：ghi、score、gb_grade、mean_speed。缺字段是 null，不是 0 或 A。 */
export function resourceFromBackend(json: Record<string, unknown>): BackendResource {
    const grade = json.gb_grade ?? json.gbGrade ?? json.siteGrade ?? json.resource_class;
    return {
        ghi: numOf(json, ['ghi', 'ghiAnnual']),
        dni: numOf(json, ['dni', 'dniAnnual']),
        score: numOf(json, ['score', 'siteScore']),
        meanSpeed: numOf(json, ['mean_speed', 'windSpeedAnnual']),
        avgTemperature: numOf(json, ['avg_temperature', 'avgTemperature']),
        grade: grade == null || String(grade) === '' ? null : String(grade),
    };
}

export function shownResource(value: number | null, digits = 1): string {
    return value == null ? '—' : value.toFixed(digits);
}
