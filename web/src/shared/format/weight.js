const formatter = new Intl.NumberFormat('uk-UA', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

export const formatWeight = (kg) => `${formatter.format(kg)} кг`;
