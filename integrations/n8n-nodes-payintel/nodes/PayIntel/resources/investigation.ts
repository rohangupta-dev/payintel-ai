import type { INodeProperties } from 'n8n-workflow';

const showForStart = { resource: ['investigation'], operation: ['start'] };

export const investigationDescription: INodeProperties[] = [
	{
		displayName: 'Operation',
		name: 'operation',
		type: 'options',
		noDataExpression: true,
		displayOptions: { show: { resource: ['investigation'] } },
		options: [
			{
				name: 'Start',
				value: 'start',
				action: 'Start an investigation',
				description:
					'Run the AI investigation agent on a failed payment and return its compliance-reviewed report. If the agent wants to recall a payment, the status is needs_approval and a human decides in PayIntel.',
				routing: {
					request: {
						method: 'POST',
						url: '/investigations',
						// The agent makes several model calls; allow it time.
						timeout: 180000,
					},
				},
			},
		],
		default: 'start',
	},
	{
		displayName: 'Transaction ID',
		name: 'transactionId',
		type: 'string',
		default: '',
		required: true,
		placeholder: 'e.g. TX1002',
		displayOptions: { show: showForStart },
		routing: {
			send: {
				type: 'body',
				property: 'transaction_id',
			},
		},
	},
];
