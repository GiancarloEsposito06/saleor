"""
Standalone verification script for GST invoice functions.
This script tests the core logic without requiring Django ORM.
"""
from decimal import Decimal
import sys
import os

# Add the saleor directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'saleor'))

# Import only the utility functions that don't require Django
from saleor.invoice.gst_invoice import (
    validate_gstin,
    extract_state_from_gstin,
    calculate_gst_components,
)


def test_gstin_validation():
    """Test GSTIN validation logic."""
    print("=" * 60)
    print("TEST 1: GSTIN Validation")
    print("=" * 60)
    
    test_cases = [
        ("27AABCU9603R1ZM", True, "Valid Maharashtra GSTIN"),
        ("29AABCU9603R1ZK", True, "Valid Karnataka GSTIN"),
        ("07AABCU9603R1ZD", True, "Valid Delhi GSTIN"),
        ("33AABCU9603R1ZT", True, "Valid Tamil Nadu GSTIN"),
        ("INVALID", False, "Invalid - too short"),
        ("27AABCU9603R1Z", False, "Invalid - 14 chars"),
        ("XXAABCU9603R1ZM", False, "Invalid - non-numeric state code"),
        ("27AABCU9603R1AM", False, "Invalid - 14th char not Z"),
        (None, False, "Invalid - None"),
        ("", False, "Invalid - empty string"),
    ]
    
    passed = 0
    failed = 0
    
    for gstin, expected, description in test_cases:
        result = validate_gstin(gstin)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} | {description}")
        print(f"       GSTIN: {gstin}")
        print(f"       Expected: {expected}, Got: {result}")
        print()
    
    print(f"Results: {passed} passed, {failed} failed\n")
    return failed == 0


def test_state_extraction():
    """Test state code extraction from GSTIN."""
    print("=" * 60)
    print("TEST 2: State Code Extraction")
    print("=" * 60)
    
    test_cases = [
        ("27AABCU9603R1ZM", "27", "Maharashtra"),
        ("29AABCU9603R1ZK", "29", "Karnataka"),
        ("07AABCU9603R1ZD", "07", "Delhi"),
        ("33AABCU9603R1ZT", "33", "Tamil Nadu"),
        ("INVALID", None, "Invalid GSTIN"),
    ]
    
    passed = 0
    failed = 0
    
    for gstin, expected, description in test_cases:
        result = extract_state_from_gstin(gstin)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} | {description}")
        print(f"       GSTIN: {gstin}")
        print(f"       Expected: {expected}, Got: {result}")
        print()
    
    print(f"Results: {passed} passed, {failed} failed\n")
    return failed == 0


def test_gst_calculations():
    """Test GST calculation logic."""
    print("=" * 60)
    print("TEST 3: GST Calculations")
    print("=" * 60)
    
    test_cases = [
        # (taxable, rate, is_intra_state, expected_cgst, expected_sgst, expected_igst, description)
        (Decimal("10000"), Decimal("0.18"), True, Decimal("900.00"), Decimal("900.00"), Decimal("0.00"), "Intra-state 18%"),
        (Decimal("10000"), Decimal("0.18"), False, Decimal("0.00"), Decimal("0.00"), Decimal("1800.00"), "Inter-state 18%"),
        (Decimal("5000"), Decimal("0.12"), True, Decimal("300.00"), Decimal("300.00"), Decimal("0.00"), "Intra-state 12%"),
        (Decimal("1000"), Decimal("0.05"), True, Decimal("25.00"), Decimal("25.00"), Decimal("0.00"), "Intra-state 5%"),
        (Decimal("10000"), Decimal("0.28"), False, Decimal("0.00"), Decimal("0.00"), Decimal("2800.00"), "Inter-state 28%"),
    ]
    
    passed = 0
    failed = 0
    
    for taxable, rate, is_intra, exp_cgst, exp_sgst, exp_igst, description in test_cases:
        result = calculate_gst_components(taxable, rate, is_intra)
        
        cgst_match = result["cgst"] == exp_cgst
        sgst_match = result["sgst"] == exp_sgst
        igst_match = result["igst"] == exp_igst
        total_match = result["total_tax"] == (exp_cgst + exp_sgst + exp_igst)
        
        all_match = cgst_match and sgst_match and igst_match and total_match
        status = "✓ PASS" if all_match else "✗ FAIL"
        
        if all_match:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} | {description}")
        print(f"       Taxable: ₹{taxable}, Rate: {float(rate)*100}%")
        print(f"       CGST: Expected ₹{exp_cgst}, Got ₹{result['cgst']}")
        print(f"       SGST: Expected ₹{exp_sgst}, Got ₹{result['sgst']}")
        print(f"       IGST: Expected ₹{exp_igst}, Got ₹{result['igst']}")
        print(f"       Total Tax: ₹{result['total_tax']}")
        print()
    
    print(f"Results: {passed} passed, {failed} failed\n")
    return failed == 0


def test_transaction_type_logic():
    """Test transaction type determination logic."""
    print("=" * 60)
    print("TEST 4: Transaction Type Logic")
    print("=" * 60)
    
    # Simulate the logic from generate_gst_invoice
    test_cases = [
        ("27AABCU9603R1ZM", "27AABCU9603R1ZM", True, "Same state (MH-MH) -> Intra-state"),
        ("27AABCU9603R1ZM", "29AABCU9603R1ZK", False, "Different states (MH-KA) -> Inter-state"),
        ("07AABCU9603R1ZD", "33AABCU9603R1ZT", False, "Different states (DL-TN) -> Inter-state"),
        ("29AABCU9603R1ZK", "29XXXXX9603R1ZK", True, "Same state code (29-29) -> Intra-state"),
    ]
    
    passed = 0
    failed = 0
    
    for seller_gstin, customer_gstin, expected_intra, description in test_cases:
        seller_state = extract_state_from_gstin(seller_gstin)
        customer_state = extract_state_from_gstin(customer_gstin)
        is_intra_state = seller_state == customer_state
        
        status = "✓ PASS" if is_intra_state == expected_intra else "✗ FAIL"
        
        if is_intra_state == expected_intra:
            passed += 1
        else:
            failed += 1
        
        transaction_type = "Intra-State" if is_intra_state else "Inter-State"
        print(f"{status} | {description}")
        print(f"       Seller State: {seller_state}, Customer State: {customer_state}")
        print(f"       Transaction Type: {transaction_type}")
        print()
    
    print(f"Results: {passed} passed, {failed} failed\n")
    return failed == 0


def run_all_tests():
    """Run all verification tests."""
    print("\n" + "=" * 60)
    print("GST INVOICE FUNCTION VERIFICATION")
    print("=" * 60 + "\n")
    
    results = []
    
    results.append(("GSTIN Validation", test_gstin_validation()))
    results.append(("State Extraction", test_state_extraction()))
    results.append(("GST Calculations", test_gst_calculations()))
    results.append(("Transaction Type Logic", test_transaction_type_logic()))
    
    print("=" * 60)
    print("OVERALL RESULTS")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} | {test_name}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("✓ ALL TESTS PASSED!")
        print("\nThe GST invoice generation functions are working correctly.")
        print("Core logic verified without requiring Django ORM.")
    else:
        print("✗ SOME TESTS FAILED")
        print("\nPlease review the failed tests above.")
    
    print("=" * 60 + "\n")
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
