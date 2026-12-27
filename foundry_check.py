"""Check the connection to Claude on Microsoft Foundry: one small request, prints the reply.

    python foundry_check.py
    python foundry_check.py --deployment claude-haiku-5-5

Settings come from .env in this folder (see .env.example):

    ANTHROPIC_FOUNDRY_API_KEY      the Key on the deployment's Details tab
    ANTHROPIC_FOUNDRY_RESOURCE     the resource name, or the Target URI copied from the portal
    ANTHROPIC_FOUNDRY_DEPLOYMENT   the deployment name (the Name column in the portal)

A failure prints what to check instead of a traceback. Exit code 0 means the deployment answered.
"""
import argparse
import os
import sys
from urllib.parse import urlparse

import anthropic
from anthropic import AnthropicFoundry
from dotenv import load_dotenv

DEFAULT_DEPLOYMENT = "claude-sonnet-5-6"


def resource_name(value: str) -> str:
    """The resource name, whether `value` is the bare name or the endpoint URL from the portal."""
    value = value.strip()
    host = urlparse(value).hostname if "://" in value else value
    return (host or "").split(".")[0]


def advice(error: Exception, deployment: str) -> str:
    """What to check for this failure, most specific first."""
    if isinstance(error, anthropic.AuthenticationError):
        return ("The key was rejected. Copy the Key from the Details tab of this deployment, and make "
                "sure it belongs to the same resource as ANTHROPIC_FOUNDRY_RESOURCE.")
    if isinstance(error, anthropic.PermissionDeniedError):
        return "The account lacks a role on the Foundry resource: Foundry User or Cognitive Services User."
    if isinstance(error, anthropic.NotFoundError):
        return (f"This resource has no deployment named '{deployment}'. Use the exact Name from "
                "Models + endpoints > Model deployments. A deployment created in the last few minutes "
                "may not be ready yet.")
    if isinstance(error, anthropic.BadRequestError):
        if "serving location" in str(error):
            return ("This deployment is Hosted on Azure and no Azure location can serve it for this "
                    "resource. Create a deployment of the same model whose Model version is Hosted on "
                    "Anthropic (Deploy > Custom settings > Model version settings), or try another model.")
        return "Foundry rejected the request itself; the message above says which part."
    if isinstance(error, anthropic.RateLimitError):
        return "Rate limit reached after retries. Wait, or raise the deployment's quota in the portal."
    if isinstance(error, anthropic.APIStatusError):
        return "Foundry answered with an error; the message above is all it said."
    if isinstance(error, anthropic.APIConnectionError):
        return ("The endpoint could not be reached. Check the resource name against the Target URI, "
                "and that this machine can reach *.services.ai.azure.com.")
    return "Unexpected failure."


def main() -> int:
    load_dotenv()  # variables already set in the shell win over .env
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--deployment", help="deployment name (default: ANTHROPIC_FOUNDRY_DEPLOYMENT)")
    args = parser.parse_args()

    missing = [name for name in ("ANTHROPIC_FOUNDRY_API_KEY", "ANTHROPIC_FOUNDRY_RESOURCE")
               if not os.environ.get(name, "").strip()]
    if missing:
        print(f"Missing in .env: {', '.join(missing)}")
        return 2
    resource = resource_name(os.environ["ANTHROPIC_FOUNDRY_RESOURCE"])
    if not resource:
        print("ANTHROPIC_FOUNDRY_RESOURCE is not a resource name or an endpoint URL.")
        return 2
    deployment = args.deployment or os.environ.get("ANTHROPIC_FOUNDRY_DEPLOYMENT", "").strip() or DEFAULT_DEPLOYMENT
    base_url = f"https://{resource}.services.ai.azure.com/anthropic/"
    print(f"Endpoint:   {base_url}")
    print(f"Deployment: {deployment}")

    client = AnthropicFoundry(api_key=os.environ["ANTHROPIC_FOUNDRY_API_KEY"].strip(), base_url=base_url)
    try:
        response = client.messages.create(
            model=deployment,
            max_tokens=1024,
            messages=[{"role": "user", "content": "Reply with the single word: ready"}],
        )
    except anthropic.APIError as error:
        print(f"FAILED: {error}")
        print(f"Check:  {advice(error, deployment)}")
        return 1

    reply = " ".join(block.text for block in response.content if block.type == "text").strip()
    print(f"Model:      {response.model}")
    print(f"Reply:      {reply!r} (stop_reason={response.stop_reason})")
    print(f"Tokens:     {response.usage.input_tokens} in, {response.usage.output_tokens} out")
    print(f"Request id: {response._request_id}")
    if response.stop_reason != "end_turn":
        print("The deployment answered but did not finish normally.")
        return 1
    print("OK: the deployment answered.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
