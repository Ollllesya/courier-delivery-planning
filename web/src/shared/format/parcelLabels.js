import { uk } from '@/shared/i18n/uk';

export const priorityLabel = (priority) => uk.priority[priority];
export const priorityTone = (priority) => (priority === 'high' ? 'priority' : 'neutral');

export const statusLabel = (status) => uk.parcelStatus[status];
const STATUS_TONES = { new: 'sky', assigned: 'yellow', delivered: 'success', failed: 'warn' };
export const statusTone = (status) => STATUS_TONES[status];

export const failureReasonLabel = (reason) => (reason ? uk.failureReason[reason] : '');
