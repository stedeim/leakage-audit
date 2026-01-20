import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import prisma from '@/lib/prisma';

export async function PUT(
  request: NextRequest,
  { params }: { params: { id: string } }
) {
  const session = await getServerSession(authOptions);

  if (!session) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
  }

  // Check permission
  if (!session.user.permissions.includes('findings.approve')) {
    return NextResponse.json({ error: 'Forbidden' }, { status: 403 });
  }

  try {
    const body = await request.json();
    const { action, notes } = body; // action: 'approve' or 'reject'

    if (!['approve', 'reject'].includes(action)) {
      return NextResponse.json({ error: 'Invalid action' }, { status: 400 });
    }

    const finding = await prisma.finding.findUnique({
      where: { id: params.id },
    });

    if (!finding) {
      return NextResponse.json({ error: 'Finding not found' }, { status: 404 });
    }

    if (finding.organizationId !== session.user.organizationId) {
      return NextResponse.json({ error: 'Forbidden' }, { status: 403 });
    }

    // Update finding status
    const newStatus = action === 'approve' ? 'ClientApproved' : 'ClientRejected';

    const updated = await prisma.finding.update({
      where: { id: params.id },
      data: {
        status: newStatus,
        reviewedAt: new Date(),
        reviewedBy: session.user.id,
        resolutionNotes: notes,
      },
      include: {
        invoices: {
          include: {
            invoice: {
              include: {
                vendor: true,
              },
            },
          },
        },
      },
    });

    // Create approval record
    await prisma.approval.create({
      data: {
        findingId: params.id,
        userId: session.user.id,
        action: action === 'approve' ? 'Approved' : 'Rejected',
        notes: notes || null,
      },
    });

    // Create audit log
    await prisma.auditLog.create({
      data: {
        organizationId: session.user.organizationId,
        userId: session.user.id,
        action: action === 'approve' ? 'Approved' : 'Rejected',
        entityType: 'Finding',
        entityId: params.id,
        findingId: params.id,
        changes: {
          from: finding.status,
          to: newStatus,
          notes,
        },
      },
    });

    return NextResponse.json({ finding: updated });
  } catch (error) {
    console.error('Error updating finding:', error);
    return NextResponse.json(
      { error: 'Failed to update finding' },
      { status: 500 }
    );
  }
}
