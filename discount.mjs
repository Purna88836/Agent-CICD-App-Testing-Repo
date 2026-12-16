export const MAX_DISCOUNT_PERCENT = 100;
export function totalAfterDiscount(subtotalCents, discountPercent) {
  if (!Number.isSafeInteger(subtotalCents) || subtotalCents < 0) throw new RangeError('Invalid subtotal');
  if (!Number.isInteger(discountPercent) || discountPercent < 0 || discountPercent > MAX_DISCOUNT_PERCENT) throw new RangeError('Invalid discount');
  return Number((BigInt(subtotalCents) * BigInt(100 - discountPercent) + 50n) / 100n);
}
