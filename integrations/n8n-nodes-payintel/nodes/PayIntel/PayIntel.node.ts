import { NodeConnectionTypes, type INodeType, type INodeTypeDescription } from 'n8n-workflow';
import { knowledgeBaseDescription } from './resources/knowledgeBase';
import { transactionDescription } from './resources/transaction';
import { investigationDescription } from './resources/investigation';

/**
 * Declarative node: every operation is a mapping from node parameters to one HTTP call on the
 * PayIntel API. n8n handles the request, errors, retries and item looping.
 *
 * Only read or analysis operations are exposed. Approving a payment recall stays with a human in
 * PayIntel itself, the same rule as PayIntel's read-only MCP server (docs/decisions.md, ADR 7 and 8).
 */
export class PayIntel implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'PayIntel',
		name: 'payIntel',
		icon: { light: 'file:payintel.svg', dark: 'file:payintel.dark.svg' },
		group: ['transform'],
		version: 1,
		subtitle: '={{$parameter["operation"] + ": " + $parameter["resource"]}}',
		description:
			'Ask a payments knowledge base, classify failed payments and run AI investigations',
		defaults: {
			name: 'PayIntel',
		},
		// Lets n8n's AI Agent node call PayIntel as a tool.
		usableAsTool: true,
		inputs: [NodeConnectionTypes.Main],
		outputs: [NodeConnectionTypes.Main],
		credentials: [
			{
				name: 'payIntelApi',
				required: true,
			},
		],
		requestDefaults: {
			baseURL: '={{$credentials.baseUrl}}',
			headers: {
				Accept: 'application/json',
				'Content-Type': 'application/json',
			},
		},
		properties: [
			{
				displayName: 'Resource',
				name: 'resource',
				type: 'options',
				noDataExpression: true,
				options: [
					{
						name: 'Investigation',
						value: 'investigation',
					},
					{
						name: 'Knowledge Base',
						value: 'knowledgeBase',
					},
					{
						name: 'Transaction',
						value: 'transaction',
					},
				],
				default: 'knowledgeBase',
			},
			...knowledgeBaseDescription,
			...transactionDescription,
			...investigationDescription,
		],
	};
}
