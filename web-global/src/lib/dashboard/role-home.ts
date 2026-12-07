export const ROLE_HOME_EMPTY = 'No role has been chosen. None is assumed.';

const MODULES: Record<string, readonly string[]> = {
  investor: ['Saved projects', 'Reports', 'Library'],
  operations: ['Plant health', 'Saved projects', 'Library'],
  developer: ['Resource', 'Saved projects', 'Reports'],
  analyst: ['Library', 'Reports', 'Saved projects'],
};

export function roleHome(role: string | null | undefined): { note: string; modules: string[] } {
  const key = (role ?? '').trim();
  const modules = MODULES[key];
  if (!modules) {
    return { note: ROLE_HOME_EMPTY, modules: ['Saved projects', 'Library', 'Reports'] };
  }
  return { note: `Modules follow the saved role ${key}.`, modules: [...modules] };
}
