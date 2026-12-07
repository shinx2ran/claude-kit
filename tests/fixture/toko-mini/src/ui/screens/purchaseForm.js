// Purchase form: one order to a supplier.
export const purchaseForm = {
  title: 'Pembelian',
  minimumOrder: 250000,
  buttons: [
    { id: 'save', label: 'Save', onClick: 'handleSave' },
    { id: 'delete', label: 'Delete', onClick: 'handleDelete' },
    { id: 'cancel', label: 'Cancel', onClick: 'handleCancel' },
  ],
};
