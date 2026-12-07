// Money is whole rupiah, stored as integers.

export const PPN_RATE = 0.11;

/** Round to a whole rupiah. */
export function roundRupiah(amount) {
  return Math.floor(amount + 0.5);
}

/** A percentage of an amount, as whole rupiah. */
export function percentOf(amount, percent) {
  return Math.floor((amount * percent) / 100);
}

/** 1250000 -> "Rp 1.250.000" */
export function formatRupiah(amount) {
  return 'Rp ' + String(amount).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}
