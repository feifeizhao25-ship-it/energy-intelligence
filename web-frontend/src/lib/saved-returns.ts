/** Logged-out pages must not invent a return, an income, or a payback. */
export const NO_SAVED_RETURNS = '登录后只显示你保存的测算。这里不展示收益率或收入。';

export function savedReturnRows<T>(): T[] {
    return [];
}
