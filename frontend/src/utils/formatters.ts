export function kg(value: string | number | null | undefined, digits = 1) {
  const number = Number(value ?? 0);
  return `${number.toLocaleString(undefined, {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits
  })} kg`;
}

export function percent(value: string | number | null | undefined) {
  const number = Number(value ?? 0);
  return `${number.toLocaleString(undefined, {
    maximumFractionDigits: 0
  })}%`;
}

export function friendlyDate(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric"
  }).format(new Date(`${value}T00:00:00`));
}

export function titleCase(value: string) {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}
