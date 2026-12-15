export const formatNumber = (n, locale = 'vi-VN') => new Intl.NumberFormat(locale).format(n);

/** "07h00-17h00" → "07:00 – 17:00" */
export const formatHours = (value) => (value ? value.replace(/h/g, ':').replace('-', ' – ') : '');

