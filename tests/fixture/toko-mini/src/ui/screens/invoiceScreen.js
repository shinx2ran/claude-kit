// Invoice screen. Print opens the print preview.
export const invoiceScreen = {
  title: 'Print preview',
  footer: 'Thank you',
  buttons: [
    { id: 'print', label: 'Print', onClick: 'handlePrint' },
    { id: 'cancel', label: 'Cancel', onClick: 'handleCancel' },
  ],
};
