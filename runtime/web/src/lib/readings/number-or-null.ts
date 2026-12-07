/** A stored reading. Null and blank stay empty; they are not turned into 0. */
export function numberOrNull(value: unknown): number | null {
    if (value == null || value === '') return null;
    const n = typeof value === 'number' ? value : Number(value);
    return Number.isFinite(n) ? n : null;
}
