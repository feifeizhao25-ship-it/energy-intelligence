/**
 * @vitest-environment jsdom
 *
 * Illustrative ITC arithmetic only. These figures are not a determination
 * of eligibility under §48E or §45Y.
 *
 * This test lives beside the App Router route, not under src/pages.
 * Next treats src/pages as the Pages Router and `next build` rejects a
 * file there that has no default page export.
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import IncentivesPage from '../../pages/IncentivesPage';

vi.mock('next/navigation', () => ({
  usePathname: () => '/incentives',
  useRouter: () => ({ push: vi.fn() }),
}));

afterEach(() => {
  cleanup();
});

function rowText(label: string): string {
  const row = screen.getByText(label).parentElement;
  if (!row) throw new Error(`missing row: ${label}`);
  return row.textContent ?? '';
}

describe('ITC illustrative calculator', () => {
  it('does not apply 30% until a rate is typed', () => {
    render(<IncentivesPage />);

    const capex = screen.getByLabelText('Eligible capital expenditure (USD)');
    expect(capex.id).toBe('itc-capex');
    expect(document.body.textContent).toContain('No rate is selected. No credit is calculated.');
    expect(document.body.textContent).not.toContain('$600,000');

    fireEvent.change(capex, { target: { value: '2000000' } });
    expect(document.body.textContent).toContain('No rate is selected. No credit is calculated.');

    fireEvent.change(screen.getByLabelText('Rate to illustrate'), { target: { value: '0.3' } });
    expect(rowText('Effective ITC rate')).toContain('30%');
    expect(rowText('Estimated tax credit')).toContain('$600,000');
    expect(rowText('Net capex after credit')).toContain('$1,400,000');

    const domestic = screen.getByRole('switch', { name: 'Domestic Content Bonus' });
    const energyCommunity = screen.getByRole('switch', { name: 'Energy Community Bonus' });
    const lowIncome = screen.getByRole('switch', { name: 'Low-Income Bonus' });
    const domesticLabel = screen.getByText('Domestic Content Bonus');

    expect(domesticLabel.tagName).toBe('LABEL');
    expect(domesticLabel.getAttribute('for')).toBe(domestic.id);
    expect(domestic.getAttribute('data-testid')).toBe('bonus-domestic-content');
    expect(domestic.tagName).toBe('BUTTON');
    expect(domestic.getAttribute('aria-checked')).toBe('false');
    domestic.focus();
    expect(document.activeElement).toBe(domestic);

    fireEvent.click(domestic);

    expect(domestic.getAttribute('aria-checked')).toBe('true');
    expect(energyCommunity.getAttribute('aria-checked')).toBe('false');
    expect(lowIncome.getAttribute('aria-checked')).toBe('false');
    expect(rowText('Estimated tax credit')).toContain('$600,000');
    expect(document.body.textContent).not.toContain('$800,000');

    const pageText = (document.body.textContent ?? '').replace(/\s+/g, ' ');
    expect(pageText).toContain('No source is selected as the one that controls.');
    expect(pageText).toContain('It is not investment advice and it is not tax advice.');
    expect(pageText).toContain('The arithmetic does not decide eligibility.');
    expect(pageText).toContain('This is not investment advice.');

    const notes = [
      'Qualifying US-manufactured steel, iron and components',
      'Brownfields, coal communities and former fossil sites',
      'Facilities serving low-income communities (capacity-limited allocation)',
    ];
    for (const note of notes) {
      const node = screen.getByText(note);
      expect(node.className).not.toMatch(/truncate|line-clamp/);
      expect(node.getAttribute('title')).toBeNull();
      expect(node.textContent).toBe(note);
    }

    expect(pageText).toContain(
      'Illustrative estimate only, computed locally from your inputs. The arithmetic does not decide eligibility. Actual credit eligibility depends on prevailing wage and apprenticeship rules, placed-in-service timing and IRS guidance. This is not investment advice. Consult a tax advisor before making investment decisions.',
    );
    expect(pageText).toContain('Show every source with its date. Do not mark a winner.');
  });
});
