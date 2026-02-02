"""Tests for ADP type definitions."""

from adp_sdk.types import (
    Capabilities,
    DiscoverResult,
    ExecuteResult,
    Field,
    FieldDefinition,
    IdentityPredicate,
    Implementation,
    InitializeResult,
    LookupIntent,
    Predicate,
    PredicateCapability,
    PredicateGroup,
    QueryIntent,
    Resource,
    ServerCapabilities,
    UsageContract,
    ValidateResult,
)


class TestResource:
    """Tests for Resource type."""

    def test_create_resource(self):
        """Test creating a Resource."""
        resource = Resource(
            resource_id="com.example:users",
            version=1,
            intent_classes=["QUERY", "LOOKUP"],
            summary="User data",
        )
        assert resource.resource_id == "com.example:users"
        assert resource.version == 1
        assert resource.intent_classes == ["QUERY", "LOOKUP"]

    def test_resource_serialization(self):
        """Test Resource serialization to JSON."""
        resource = Resource(
            resource_id="com.example:users",
            summary="User data",
        )
        data = resource.model_dump(by_alias=True, exclude_none=True)
        assert data["resourceId"] == "com.example:users"
        assert data["summary"] == "User data"

    def test_resource_deserialization(self):
        """Test Resource deserialization from JSON."""
        data = {
            "resourceId": "com.example:users",
            "intentClasses": ["QUERY"],
            "summary": "User data",
        }
        resource = Resource.model_validate(data)
        assert resource.resource_id == "com.example:users"
        assert resource.intent_classes == ["QUERY"]


class TestIntents:
    """Tests for Intent types."""

    def test_lookup_intent(self):
        """Test creating a LookupIntent."""
        intent = LookupIntent(
            intent_class="LOOKUP",
            key=IdentityPredicate(field_id="id", op="EQ", value=123),
            projections=["name", "email"],
        )
        assert intent.intent_class == "LOOKUP"
        assert intent.key.field_id == "id"
        assert intent.key.value == 123

    def test_query_intent(self):
        """Test creating a QueryIntent."""
        intent = QueryIntent(
            intent_class="QUERY",
            predicates=PredicateGroup(
                op="AND",
                predicates=[
                    Predicate(field_id="status", op="EQ", value="active"),
                ],
            ),
            projections=["id", "name"],
            limit=100,
        )
        assert intent.intent_class == "QUERY"
        assert intent.limit == 100

    def test_intent_serialization(self):
        """Test Intent serialization."""
        intent = LookupIntent(
            intent_class="LOOKUP",
            key=IdentityPredicate(field_id="id", op="EQ", value=123),
        )
        data = intent.model_dump(by_alias=True, exclude_none=True)
        assert data["intentClass"] == "LOOKUP"
        assert data["key"]["fieldId"] == "id"


class TestResponses:
    """Tests for Response types."""

    def test_initialize_result(self):
        """Test InitializeResult."""
        result = InitializeResult(
            protocol_version="2026-01-20",
            capabilities=ServerCapabilities(),
            server_info=Implementation(name="test-server", version="1.0.0"),
        )
        assert result.protocol_version == "2026-01-20"
        assert result.server_info.name == "test-server"

    def test_discover_result(self):
        """Test DiscoverResult."""
        result = DiscoverResult(
            resources=[
                Resource(resource_id="com.example:users", summary="Users"),
            ]
        )
        assert len(result.resources) == 1
        assert result.resources[0].resource_id == "com.example:users"

    def test_execute_result(self):
        """Test ExecuteResult."""
        result = ExecuteResult(
            results=[
                {"id": 1, "name": "Alice"},
                {"id": 2, "name": "Bob"},
            ]
        )
        assert len(result.results) == 2
        assert result.results[0]["name"] == "Alice"

    def test_validate_result(self):
        """Test ValidateResult."""
        result = ValidateResult(valid=True)
        assert result.valid is True

        result_invalid = ValidateResult(
            valid=False,
            issues=[],
        )
        assert result_invalid.valid is False


class TestFieldDefinition:
    """Tests for FieldDefinition type."""

    def test_field_definition(self):
        """Test creating a FieldDefinition."""
        field = FieldDefinition(
            field_id="user_id",
            type="STRING",
            description="Unique user identifier",
        )
        assert field.field_id == "user_id"
        assert field.type == "STRING"

    def test_field_alias(self):
        """Test that Field is an alias for FieldDefinition."""
        assert Field is FieldDefinition


class TestUsageContract:
    """Tests for UsageContract type."""

    def test_usage_contract(self):
        """Test creating a UsageContract."""
        contract = UsageContract(
            fields=[
                FieldDefinition(field_id="id", type="INTEGER"),
                FieldDefinition(field_id="name", type="STRING"),
            ],
            capabilities=Capabilities(
                predicates=[
                    PredicateCapability(
                        field_id="id",
                        usage="OPTIONAL",
                        operators=["EQ"],
                    ),
                ],
            ),
        )
        assert len(contract.fields) == 2
        assert contract.fields[0].field_id == "id"
