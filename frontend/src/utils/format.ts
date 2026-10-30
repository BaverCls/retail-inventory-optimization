export const money = (value: number) =>
  `₺${value.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
export const number = (value: number) => value.toLocaleString("en-US");
