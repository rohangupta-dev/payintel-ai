import type { INodeProperties } from 'n8n-workflow';

const showForClassify = { resource: ['transaction'], operation: ['classify'] };

export const transactionDescription: INodeProperties[] = [
	{
		displayName: 'Operation',
		name: 'operation',
		type: 'options',
		noDataExpression: true,
		displayOptions: { show: { resource: ['transaction'] } },
		options: [
			{
				name: 'Classify',
				value: 'classify',
				action: 'Classify a failed transaction',
				description:
					'Classify why a payment failed, with severity and a recommended next step, using the error-code runbook',
				routing: {
					request: {
						method: 'POST',
						url: '/classify',
					},
				},
			},
		],
		default: 'classify',
	},
	{
		displayName: 'Transaction ID',
		name: 'transactionId',
		type: 'string',
		default: '',
		required: true,
		placeholder: 'e.g. TX1002',
		displayOptions: { show: showForClassify },
		routing: {
			send: {
				type: 'body',
				property: 'transaction_id',
			},
		},
	},
];
