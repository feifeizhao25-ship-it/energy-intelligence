export async function downloadAccountExport(token: string, fetchImpl: typeof fetch = fetch): Promise<Blob> {
  const response = await fetchImpl('/api/v1/privacy/export', {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new Error('Export failed');
  }
  return response.blob();
}

export async function deleteAccount(token: string, fetchImpl: typeof fetch = fetch): Promise<void> {
  const response = await fetchImpl('/api/v1/privacy/delete-account', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ confirm: 'DELETE' }),
  });
  if (!response.ok) {
    throw new Error('Delete failed');
  }
}
