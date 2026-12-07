export const PRODUCTS = [
  { code: 'PLY-MR-018', name: 'Multiplek Meranti 18mm', brand: 'Meranti', price: 310000 },
  { code: 'HPL-TH-014', name: 'HPL Taco TH-014 Walnut', brand: 'Taco', price: 199900 },
  { code: 'HPL-AC-203', name: 'HPL Aica AC-203 Grey', brand: 'Aica', price: 240000 },
  { code: 'EDG-TC-022', name: 'Edging Taco 22mm', brand: 'taco', price: 9990 },
  { code: 'PLY-MR-012', name: 'Multiplek Meranti 12mm', brand: 'Meranti', price: 215500 },
  { code: 'HPL-TH-001', name: 'HPL Taco TH-001 Putih Gloss', brand: 'Taco', price: 185000 },
];

/** The product with this code, or undefined. */
export function findByCode(products, code) {
  return products.find((product) => product.code === code);
}

/** { brand: [products] }, with brands exactly as written on each product. */
export function groupByBrand(products) {
  const groups = {};
  for (const product of products) {
    (groups[product.brand] ??= []).push(product);
  }
  return groups;
}

/** Products whose name contains the text, ignoring case. */
export function searchByName(products, text) {
  const needle = text.trim().toLowerCase();
  return products.filter((product) => product.name.toLowerCase().includes(needle));
}
