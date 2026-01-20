import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { PDFService } from '@/services/pdf.service';

export async function POST(request: NextRequest) {
  const session = await getServerSession(authOptions);

  if (!session) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
  }

  // Check permission
  if (!session.user.permissions.includes('reports.export')) {
    return NextResponse.json({ error: 'Forbidden' }, { status: 403 });
  }

  try {
    const body = await request.json();
    const { findingIds, vendorId } = body;

    // Generate PDF
    const pdfBuffer = await PDFService.generateDisputePacket({
      organizationId: session.user.organizationId,
      findingIds: findingIds || undefined,
      vendorId: vendorId || undefined,
      includeAllFindings: !findingIds && !vendorId,
    });

    // Return PDF
    return new NextResponse(pdfBuffer, {
      headers: {
        'Content-Type': 'application/pdf',
        'Content-Disposition': `attachment; filename="dispute-packet-${Date.now()}.pdf"`,
      },
    });
  } catch (error) {
    console.error('Error generating dispute packet:', error);
    return NextResponse.json(
      { error: 'Failed to generate dispute packet' },
      { status: 500 }
    );
  }
}
