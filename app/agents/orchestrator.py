# Paste orchestrator.py code here
"""LangGraph orchestrator for the pricing workflow."""
import uuid
from datetime import datetime
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage
import operator
import structlog

from app.agents.scraper_agent import ScraperAgent
from app.agents.sentiment_agent import SentimentAgent
from app.agents.pricing_agent import PricingAgent
from app.models.schemas import AgentState, CompetitorProduct

logger = structlog.get_logger()


class WorkflowState(TypedDict):
    """State for the LangGraph workflow."""
    task_id: str
    product: CompetitorProduct
    agent_state: AgentState
    messages: Annotated[list[BaseMessage], operator.add]
    status: str


class PricingOrchestrator:
    """Orchestrates the multi-agent pricing workflow using LangGraph."""
    
    def __init__(self):
        self.scraper_agent = ScraperAgent()
        self.sentiment_agent = SentimentAgent()
        self.pricing_agent = PricingAgent()
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state machine."""
        
        # Define nodes
        async def scrape_node(state: WorkflowState) -> WorkflowState:
            """Run scraper agent."""
            logger.info("node_start", node="scraper", task_id=state['task_id'])
            state['agent_state'] = await self.scraper_agent.run(state['agent_state'])
            state['status'] = 'scraping_complete'
            return state
        
        async def sentiment_node(state: WorkflowState) -> WorkflowState:
            """Run sentiment agent."""
            logger.info("node_start", node="sentiment", task_id=state['task_id'])
            state['agent_state'] = await self.sentiment_agent.run(state['agent_state'])
            state['status'] = 'sentiment_complete'
            return state
        
        async def pricing_node(state: WorkflowState) -> WorkflowState:
            """Run pricing agent."""
            logger.info("node_start", node="pricing", task_id=state['task_id'])
            state['agent_state'] = await self.pricing_agent.run(state['agent_state'])
            state['status'] = 'pricing_complete'
            return state
        
        def should_continue(state: WorkflowState) -> str:
            """Determine next step based on errors."""
            if state['agent_state'].errors:
                logger.error("workflow_errors", errors=state['agent_state'].errors)
                return "end"
            return "continue"
        
        # Build graph
        workflow = StateGraph(WorkflowState)
        
        # Add nodes
        workflow.add_node("scrape", scrape_node)
        workflow.add_node("sentiment", sentiment_node)
        workflow.add_node("pricing", pricing_node)
        
        # Define edges
        workflow.set_entry_point("scrape")
        workflow.add_conditional_edges(
            "scrape",
            should_continue,
            {
                "continue": "sentiment",
                "end": END
            }
        )
        workflow.add_conditional_edges(
            "sentiment",
            should_continue,
            {
                "continue": "pricing",
                "end": END
            }
        )
        workflow.add_edge("pricing", END)
        
        return workflow.compile()
    
    async def run_pricing_workflow(self, product: CompetitorProduct) -> AgentState:
        """Execute the complete pricing workflow for a product."""
        
        task_id = str(uuid.uuid4())
        logger.info("workflow_start", task_id=task_id, product_id=product.id)
        
        # Initialize state
        initial_state = WorkflowState(
            task_id=task_id,
            product=product,
            agent_state=AgentState(
                task_id=task_id,
                product_id=product.id,
                product=product,
                competitor_matches=[],
                sentiment=None,
                pricing_recommendation=None,
                errors=[],
                metadata={
                    'started_at': datetime.utcnow().isoformat()
                }
            ),
            messages=[],
            status='initialized'
        )
        
        try:
            # Execute workflow
            final_state = await self.graph.ainvoke(initial_state)
            
            # Update metadata
            final_state['agent_state'].metadata['completed_at'] = datetime.utcnow().isoformat()
            final_state['agent_state'].metadata['status'] = final_state['status']
            
            logger.info(
                "workflow_complete",
                task_id=task_id,
                status=final_state['status'],
                errors=len(final_state['agent_state'].errors)
            )
            
            return final_state['agent_state']
            
        except Exception as e:
            logger.error("workflow_failed", task_id=task_id, error=str(e))
            initial_state['agent_state'].errors.append(f"Workflow error: {str(e)}")
            return initial_state['agent_state']