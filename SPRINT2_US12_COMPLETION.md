# Sprint 2 US-12: View Pending Offers - COMPLETE ✅

## User Story
**US-12**: As a seller, I want to view all pending offers on my listing so I can compare and decide which to accept.

## Implementation Status: COMPLETE ✅

### Endpoint
```
GET /api/offers/listing/<listing_id>
```

### Implementation Details

**File**: `app/offers/routes.py`

**Helper Functions** (all ≤40 lines):
1. `_verify_listing_ownership()` - 12 lines
   - Validates listing exists and user is owner
   - Returns 404 if listing not found/inactive
   - Returns 403 if user is not owner

2. `_fetch_offers_for_listing()` - 16 lines
   - Fetches offers with buyer and swap listing details
   - Includes all required fields via JOIN
   - Sorts by created_at DESC

3. `get_listing_offers()` - 26 lines (main route)
   - Orchestrates the flow
   - Handles empty state
   - Returns formatted response

### Acceptance Criteria Coverage

| AC | Description | Implementation | Test Coverage |
|----|-------------|----------------|---------------|
| ✅ AC1 | Return all offer details | Lines 195-211 | 2 tests |
| ✅ AC2 | Show buyer contact details | Lines 198-200 | 1 test |
| ✅ AC3 | Return 404 if listing doesn't exist | Lines 177-183 | 2 tests |
| ✅ AC4 | Empty state message when no offers | Lines 237-246 | 2 tests |
| ✅ AC5 | Filter by status (default: pending) | Line 232 | 3 tests |
| ✅ AC6 | Show swap item details | Lines 201-204 | 2 tests |
| ✅ AC7 | Return 403 if not owner | Lines 185-188 | 2 tests |
| ✅ AC8 | Sort by newest first | Line 210 | 2 tests |

**Total**: 8/8 ACs implemented and tested ✅

### Test Coverage

**File**: `tests/api/test_offers_sprint2_us12.py`

**Test Statistics**:
- Total tests: 16
- Passing: 16/16 (100%)
- Coverage: 92% overall
- Each AC has dedicated test class

**Test Classes**:
1. `TestViewPendingOffersAC1` - Return all details (2 tests)
2. `TestViewPendingOffersAC2` - Buyer contact (1 test)
3. `TestViewPendingOffersAC3` - 404 handling (2 tests)
4. `TestViewPendingOffersAC4` - Empty state (2 tests)
5. `TestViewPendingOffersAC5` - Status filter (3 tests)
6. `TestViewPendingOffersAC6` - Swap details (2 tests)
7. `TestViewPendingOffersAC7` - Authorization (2 tests)
8. `TestViewPendingOffersAC8` - Sorting (2 tests)

### Code Quality Metrics

| Metric | Requirement | Actual | Status |
|--------|-------------|--------|--------|
| Pylint Score | ≥7.0 | 10.0/10 | ✅ PASS |
| Function Length | ≤40 lines | 26 max | ✅ PASS |
| Test Coverage | ≥70% | 92% | ✅ PASS |
| Tests Passing | 100% | 233/233 | ✅ PASS |

### Response Format

**Success (200)**:
```json
{
  "listing_id": 1,
  "listing_title": "Calculus Textbook",
  "status_filter": "pending",
  "total_offers": 2,
  "offers": [
    {
      "id": 2,
      "offer_type": "swap",
      "price_offer": null,
      "swap_listing_id": 3,
      "status": "pending",
      "created_at": "2026-01-01 11:00:00",
      "updated_at": "2026-01-01 11:00:00",
      "buyer_id": 2,
      "buyer_name": "John Doe",
      "buyer_email": "john@mymail.nyp.edu.sg",
      "buyer_contact": "91234567",
      "swap_listing_title": "Scientific Calculator",
      "swap_listing_condition": "Like New",
      "swap_listing_category": "Electronics",
      "swap_listing_owner": "John Doe"
    },
    {
      "id": 1,
      "offer_type": "price",
      "price_offer": 75.0,
      "swap_listing_id": null,
      "status": "pending",
      "created_at": "2026-01-01 10:00:00",
      "updated_at": "2026-01-01 10:00:00",
      "buyer_id": 1,
      "buyer_name": "Jane Smith",
      "buyer_email": "jane@mymail.nyp.edu.sg",
      "buyer_contact": "98765432",
      "swap_listing_title": null,
      "swap_listing_condition": null,
      "swap_listing_category": null,
      "swap_listing_owner": null
    }
  ]
}
```

**Empty State (200)**:
```json
{
  "listing_id": 1,
  "listing_title": "Calculus Textbook",
  "status_filter": "pending",
  "total_offers": 0,
  "message": "No pending offers yet.",
  "offers": []
}
```

**Errors**:
- `401` - Authentication required
- `403` - Only listing owner can view offers
- `404` - Listing not found

### Business Value

✅ **Sellers can**:
- View all pending offers in one place
- Compare multiple offers side by side
- See buyer contact information for follow-up
- Evaluate swap offers with item details
- Filter by offer status (pending/accepted/rejected)

✅ **System ensures**:
- Only listing owners can view offers
- Offers sorted by newest first for easy review
- Clear empty state when no offers exist
- Comprehensive offer details for informed decisions

## Next Steps

US-12 is **COMPLETE** and ready for:
1. ✅ Code review
2. ✅ Merge to main
3. ⏭️ Continue to US-13 (Accept Offer)

---

**Completed**: 2026-06-13
**Developer**: Phyu Sin Myat
**Co-Authored-By**: Claude Sonnet 4.5 <noreply@anthropic.com>
