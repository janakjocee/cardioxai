import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  const host = request.headers.get('x-forwarded-host') || request.headers.get('host');
  const proto = request.headers.get('x-forwarded-proto') || 'https';
  const baseUrl = host ? `${proto}://${host}` : 'https://cardioxaiia.vercel.app';

  return NextResponse.json(
    {
      issuer: baseUrl,
      authorization_endpoint: `${baseUrl}/api/smart/authorize`,
      token_endpoint: `${baseUrl}/api/smart/token`,
      token_endpoint_auth_methods_supported: [
        'client_secret_basic',
        'private_key_jwt',
        'none'
      ],
      grant_types_supported: ['authorization_code'],
      registration_endpoint: `${baseUrl}/api/smart/register`,
      scopes_supported: [
        'openid',
        'profile',
        'fhirUser',
        'launch',
        'launch/patient',
        'patient/*.read',
        'patient/*.write',
        'patient/Observation.read',
        'patient/Patient.read',
        'patient/RiskAssessment.write',
        'offline_access'
      ],
      response_types_supported: ['code'],
      management_endpoint: `${baseUrl}/api/smart/manage`,
      introspection_endpoint: `${baseUrl}/api/smart/introspect`,
      capabilities: [
        'launch-ehr',
        'launch-standalone',
        'client-public',
        'client-confidential-symmetric',
        'sso-openid-connect',
        'context-ehr-patient',
        'context-standalone-patient',
        'permission-patient',
        'permission-user'
      ]
    },
    {
      headers: {
        'Cache-Control': 'public, max-age=3600'
      }
    }
  );
}
