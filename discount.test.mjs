import assert from 'node:assert/strict';
import { test } from 'node:test';
import { totalAfterDiscount } from './discount.mjs';
test('applies an integer discount and rounds to cents', () => {
  assert.equal(totalAfterDiscount(2000, 20), 1600);
  assert.equal(totalAfterDiscount(125, 10), 113);
  assert.equal(totalAfterDiscount(2000, 0), 2000);
});
test('rejects invalid inputs', () => {
  assert.throws(() => totalAfterDiscount(-100, 10), RangeError);
  assert.throws(() => totalAfterDiscount(2000, 101), RangeError);
  assert.throws(() => totalAfterDiscount(2000, -1), RangeError);
});

test('accepts the approved cap and rejects a higher discount', () => {
  assert.equal(totalAfterDiscount(2000, 25), 1500);
  assert.throws(() => totalAfterDiscount(2000, 26), RangeError);
});
