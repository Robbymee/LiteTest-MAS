from protocol.transport import InMemoryTransport, TransportMessage
from evaluation.m11.communication_ledger import CommunicationLedger, audit_no_double_count


def test_transport_receipt_counts_actual_encoded_frame_once():
    transport = InMemoryTransport()
    receipt = transport.send(TransportMessage("m1", "ACTION", "Planner", "Solver", b"payload"))
    ledger = CommunicationLedger()
    ledger.add_receipt(receipt)
    assert receipt.total_bytes_written == receipt.frame_header_bytes + receipt.payload_bytes
    assert ledger.application_wire_bytes == receipt.total_bytes_written
    assert audit_no_double_count([receipt], ledger.application_wire_bytes)
