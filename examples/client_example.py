"""
Example client for MCP CRM Server.

This demonstrates how to interact with the MCP server programmatically.
"""

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    """Run example client."""
    
    # Configure server parameters
    server_params = StdioServerParameters(
        command="python",
        args=["-m", "src.server"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize
            await session.initialize()
            
            # List available tools
            tools = await session.list_tools()
            print("Available tools:")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description}")
            print()
            
            # Create users
            print("Creating users...")
            
            users = [
                {
                    "name": "Ana Silva",
                    "email": "ana.silva@techcorp.com",
                    "description": "Engenheira de software senior com 8 anos de experiência em Python, Django e arquitetura de microsserviços. Lidera equipe de 5 desenvolvedores."
                },
                {
                    "name": "Carlos Mendes",
                    "email": "carlos.mendes@innovate.com",
                    "description": "Product Manager com background em UX design. Especialista em metodologias ágeis e discovery de produto. Já lançou 3 produtos de sucesso."
                },
                {
                    "name": "Mariana Costa",
                    "email": "mariana.costa@datascience.ai",
                    "description": "Cientista de dados focada em machine learning e NLP. Doutora em Inteligência Artificial pela USP. Publicou 15 artigos em conferências internacionais."
                },
                {
                    "name": "Pedro Oliveira",
                    "email": "pedro.oliveira@devops.io",
                    "description": "Engenheiro DevOps especialista em Kubernetes, Terraform e AWS. Implementou pipelines CI/CD para mais de 20 projetos. Certificado AWS Solutions Architect."
                },
                {
                    "name": "Juliana Ferreira",
                    "email": "juliana.ferreira@design.studio",
                    "description": "UX/UI Designer com paixão por acessibilidade e design inclusivo. Vencedora de 3 prêmios de design. Especialista em Figma e Design Systems."
                }
            ]
            
            created_users = []
            for user in users:
                result = await session.call_tool(
                    "create_user",
                    arguments=user
                )
                response = json.loads(result.content[0].text)
                print(f"  Created: {user['name']} -> ID: {response.get('id')}")
                created_users.append(response.get('id'))
            
            print(f"\nCreated {len(created_users)} users\n")
            
            # Search for users
            print("Searching for 'desenvolvedor Python'...")
            search_result = await session.call_tool(
                "search_users",
                arguments={"query": "desenvolvedor Python", "top_k": 3}
            )
            results = json.loads(search_result.content[0].text)
            print(f"Found {len(results)} results:")
            for r in results:
                print(f"  - {r['name']} (score: {r['score']}): {r['description'][:80]}...")
            print()
            
            print("Searching for 'machine learning'...")
            search_result = await session.call_tool(
                "search_users",
                arguments={"query": "machine learning", "top_k": 2}
            )
            results = json.loads(search_result.content[0].text)
            print(f"Found {len(results)} results:")
            for r in results:
                print(f"  - {r['name']} (score: {r['score']}): {r['description'][:80]}...")
            print()
            
            print("Searching for 'designer UX'...")
            search_result = await session.call_tool(
                "search_users",
                arguments={"query": "designer UX", "top_k": 2}
            )
            results = json.loads(search_result.content[0].text)
            print(f"Found {len(results)} results:")
            for r in results:
                print(f"  - {r['name']} (score: {r['score']}): {r['description'][:80]}...")
            print()
            
            # Get user by ID
            print(f"Getting user with ID {created_users[0]}...")
            user_result = await session.call_tool(
                "get_user",
                arguments={"user_id": created_users[0]}
            )
            user = json.loads(user_result.content[0].text)
            print(f"  Found: {user['name']} ({user['email']})")
            print(f"  Description: {user['description'][:100]}...")
            print()
            
            # List all users
            print("Listing all users...")
            list_result = await session.call_tool(
                "list_users",
                arguments={"limit": 10}
            )
            all_users = json.loads(list_result.content[0].text)
            print(f"Total users: {len(all_users)}")
            for u in all_users:
                print(f"  - ID {u['id']}: {u['name']} ({u['email']})")
            print()
            
            # Health check
            print("Health check...")
            health_result = await session.call_tool(
                "health_check",
                arguments={}
            )
            health = json.loads(health_result.content[0].text)
            print(f"  Status: {health['status']}")
            print(f"  Database: {health['database_type']}")
            print(f"  Total users: {health['total_users']}")
            print(f"  Vector stats: {health['vector_stats']}")


if __name__ == "__main__":
    asyncio.run(main())
