import type {
	IAuthenticateGeneric,
	ICredentialTestRequest,
	ICredentialType,
	INodeProperties,
} from 'n8n-workflow';

/**
 * Where the PayIntel API runs. PayIntel is a local demo service, so the only setting is its
 * base URL. When n8n runs in Docker and PayIntel on the same machine, use
 * http://host.docker.internal:8000 instead of localhost.
 */
export class PayIntelApi implements ICredentialType {
	name = 'payIntelApi';

	displayName = 'PayIntel API';

	icon = {
		light: 'file:../nodes/PayIntel/payintel.svg',
		dark: 'file:../nodes/PayIntel/payintel.dark.svg',
	} as const;

	documentationUrl =
		'https://github.com/rohangupta-dev/payintel-ai/tree/main/integrations/n8n-nodes-payintel#credentials';

	properties: INodeProperties[] = [
		{
			displayName: 'Base URL',
			name: 'baseUrl',
			type: 'string',
			default: 'http://127.0.0.1:8000',
			required: true,
			description: 'URL of the PayIntel API, without a trailing slash',
		},
		{
			displayName: 'API Key',
			name: 'apiKey',
			type: 'string',
			typeOptions: { password: true },
			default: '',
			description:
				'Optional. Sent as the X-API-Key header, for when PayIntel runs behind a gateway that requires a key.',
		},
	];

	authenticate: IAuthenticateGeneric = {
		type: 'generic',
		properties: {
			headers: {
				'X-API-Key': '={{$credentials.apiKey}}',
			},
		},
	};

	// "Test" in the credential dialog calls the health endpoint.
	test: ICredentialTestRequest = {
		request: {
			baseURL: '={{$credentials.baseUrl}}',
			url: '/health',
		},
	};
}
