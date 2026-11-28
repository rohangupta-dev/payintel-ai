import type { INodeProperties } from 'n8n-workflow';

const showForAsk = { resource: ['knowledgeBase'], operation: ['ask'] };

export const knowledgeBaseDescription: INodeProperties[] = [
	{
		displayName: 'Operation',
		name: 'operation',
		type: 'options',
		noDataExpression: true,
		displayOptions: { show: { resource: ['knowledgeBase'] } },
		options: [
			{
				name: 'Ask',
				value: 'ask',
				action: 'Ask the knowledge base',
				description:
					'Answer a payments-operations question from runbooks, policies and incident reports, with cited sources',
				routing: {
					request: {
						method: 'POST',
						url: '/ask',
					},
				},
			},
		],
		default: 'ask',
	},
	{
		displayName: 'Question',
		name: 'question',
		type: 'string',
		typeOptions: { rows: 3 },
		default: '',
		required: true,
		placeholder: 'e.g. A payment failed with E1045. Can we resend it?',
		displayOptions: { show: showForAsk },
		description:
			'The question to answer. PayIntel blocks prompt injection, redacts personal data and declines questions its knowledge base does not cover.',
		routing: {
			send: {
				type: 'body',
				property: 'question',
			},
		},
	},
];
