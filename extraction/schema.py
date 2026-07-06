from enum import Enum
from pydantic import BaseModel, Field
from typing import List, Literal, Optional

# -----------------------------------------------------------------------------
# Node Models
# -----------------------------------------------------------------------------

class Document(BaseModel):
    id: str = Field(..., description="The external_id or accession number of the document")
    title: Optional[str] = Field(None, description="Title of the document or article")
    source: Optional[str] = Field(None, description="Source of the document (e.g., 'SEC EDGAR', 'MarketAux')")
    date: Optional[str] = Field(None, description="Published or filed date (ISO format)")
    document_type: str = Field(..., description="Type of document (e.g., '10-K', '8-K', 'news_article', 'transcript')")

class Company(BaseModel):
    id: str = Field(..., description="The ticker symbol or canonical name of the company (e.g., 'MSFT')")
    name: str = Field(..., description="The full name of the company")
    sector: Optional[str] = Field(None, description="The industry sector (e.g., 'Technology')")
    cik: Optional[str] = Field(None, description="SEC Central Index Key, if available")

class Person(BaseModel):
    id: str = Field(..., description="The full name of the person (e.g., 'Satya Nadella')")
    name: str = Field(..., description="The full name of the person")
    role: Optional[str] = Field(None, description="General role (e.g., 'CEO', 'Director')")

class Product(BaseModel):
    id: str = Field(..., description="The name of the product or service (e.g., 'Azure')")
    name: str = Field(..., description="The name of the product")
    category: Optional[str] = Field(None, description="Product category (e.g., 'Cloud Computing')")

class BusinessConcept(BaseModel):
    id: str = Field(..., description="A short, unique identifier for the concept or risk (e.g., 'supply_chain_disruption', 'ai_adoption')")
    name: str = Field(..., description="The name of the concept or topic")
    category: Optional[str] = Field(None, description="Category (e.g., 'regulatory', 'macroeconomic', 'technology_trend')")
    summary: str = Field(..., description="A brief summary of what this concept means in context")

class Event(BaseModel):
    id: str = Field(..., description="A short, unique identifier for the event")
    description: str = Field(..., description="What happened")
    date: Optional[str] = Field(None, description="When the event occurred (ISO format or descriptive)")

class FinancialMetric(BaseModel):
    id: str = Field(..., description="A short unique identifier for the metric instance (e.g., 'msft_revenue_q3_2024')")
    name: str = Field(..., description="Name of the metric (e.g., 'Revenue', 'EPS', 'Net Income')")
    value: str = Field(..., description="The value of the metric (e.g., '12.5 billion', '1.45')")
    period: Optional[str] = Field(None, description="The time period this metric covers (e.g., 'Q3 2024', 'FY2023')")
    currency: Optional[str] = Field(None, description="Currency, if applicable (e.g., 'USD')")

# -----------------------------------------------------------------------------
# Relationship / Edge Models
# -----------------------------------------------------------------------------

class RelationshipType(str, Enum):
    SUPPLIES_TO = "SUPPLIES_TO"
    COMPETES_WITH = "COMPETES_WITH"
    PARTNERS_WITH = "PARTNERS_WITH"
    SUBSIDIARY_OF = "SUBSIDIARY_OF"
    EXECUTIVE_OF = "EXECUTIVE_OF"
    BOARD_MEMBER_OF = "BOARD_MEMBER_OF"
    PRODUCES = "PRODUCES"
    ACQUIRED = "ACQUIRED"
    INVESTS_IN = "INVESTS_IN"
    LOCATED_IN = "LOCATED_IN"
    REGULATORY_ACTION = "REGULATORY_ACTION"
    HAS_METRIC = "HAS_METRIC"
    MENTIONS = "MENTIONS"
    EXPOSED_TO = "EXPOSED_TO"
    RELATED_TO = "RELATED_TO"

class Edge(BaseModel):
    source_node_id: str = Field(..., description="The ID of the source node")
    target_node_id: str = Field(..., description="The ID of the target node")
    relationship_type: RelationshipType = Field(..., description="The type of relationship between the source and target")
    confidence: Literal["high", "medium", "low"] = Field(..., description="How confident is this relationship extraction?")
    source_document_id: str = Field(..., description="The external_id of the document this was extracted from")
    text_span: str = Field(..., description="The exact quote from the text that proves this relationship")
    description: Optional[str] = Field(None, description="Optional brief description of the relationship's context")

# -----------------------------------------------------------------------------
# Extraction Output Wrapper
# -----------------------------------------------------------------------------

class ExtractionResult(BaseModel):
    """
    The top-level schema the LLM is expected to output.
    """
    documents: List[Document] = Field(default_factory=list)
    companies: List[Company] = Field(default_factory=list)
    people: List[Person] = Field(default_factory=list)
    products: List[Product] = Field(default_factory=list)
    concepts: List[BusinessConcept] = Field(default_factory=list)
    events: List[Event] = Field(default_factory=list)
    financial_metrics: List[FinancialMetric] = Field(default_factory=list)
    
    edges: List[Edge] = Field(default_factory=list)
