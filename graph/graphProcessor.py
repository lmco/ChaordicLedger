import argparse
from datetime import datetime
import io
import json
import logging
import sys
import ipfshttpclient

log = logging.getLogger(__name__)


def configureLogging():
    formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s',
                                  '%Y-%m-%dT%H:%M:%SZ')

    log.setLevel(logging.DEBUG)

    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.DEBUG)
    stdout_handler.setFormatter(formatter)

    log.addHandler(stdout_handler)


def throwIfMissingElement(typeName, elementname, content):
    # Element names are matched without regard to case: the chaincode sends
    # "NodeID" where the command line documents "nodeid".
    if elementname.lower() not in (str(key).lower() for key in content):
        raise ValueError(
            f'A {typeName} must contain the element \"{elementname}\".')


def validateNodeData(node):
    if not isinstance(node, dict):
        raise ValueError("A node must be a JSON object.")
    throwIfMissingElement("node", "nodeid", node)
    throwIfMissingElement("node", "fileid", node)


def validateRelationshipData(relationship):
    if not isinstance(relationship, dict):
        raise ValueError("A relationship must be a JSON object.")
    throwIfMissingElement("relationship", "nodeida", relationship)
    throwIfMissingElement("relationship", "nodeidb", relationship)


def validateNode(content):
    possibleNode = json.loads(content)
    # An empty object means "no node given".
    if possibleNode != {}:
        validateNodeData(possibleNode)
    return possibleNode


def validateRelationship(content):
    possibleRelationship = json.loads(content)
    # An empty object means "no relationship given".
    if possibleRelationship != {}:
        validateRelationshipData(possibleRelationship)
    return possibleRelationship


def validateArgs():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-i",
        "--ipfsapiserver",
        action="store",
        help="The address of the IPFS API (e.g. /dns/localhost/tcp/5001/http)",
        required=False,
        default="/dns/ipfs-rpc-api/tcp/5001/http")
    # parser.add_argument("-g", "--graphfile", action="store",
    #                     help="The name of the file representing the graph", required=True, default="graph.json")
    parser.add_argument("-m",
                        "--mode",
                        action="store",
                        help="Execution mode: [init|read|write]",
                        choices=["init", "read", "write"],
                        required=False,
                        default="init")
    parser.add_argument("-n",
                        "--node",
                        action="store",
                        help="A node to add",
                        required=False,
                        default="{}")
    parser.add_argument("-r",
                        "--relationship",
                        action="store",
                        help="A relationship to add",
                        required=False,
                        default="{}")

    args = parser.parse_args()

    node = validateNode(args.node)
    relationship = validateRelationship(args.relationship)

    client = ipfshttpclient.connect(args.ipfsapiserver)

    return (client, args.mode, node, relationship)


if __name__ == "__main__":
    starttime = datetime.utcnow()

    configureLogging()
    (client, mode, jsonNode, jsonRelationship) = validateArgs()

    log.info("Mode: %s", mode)
    log.info("Node: %s", jsonNode)
    log.info("Relationship: %s", jsonRelationship)

    if mode == "init":
        initialGraphState = {"nodes": [], "edges": []}

        # with open("/graph.json", "wb") as f:
        #     json.dump(initialGraphState, f)

        jsonStr = json.dumps(initialGraphState)
        #response = client.files.write("/", jsonStr.encode('utf-8'))
        #response = client.files.write("/graph.json", "graph.json")
        response = client.files.write("/graph.json",
                                      io.BytesIO(jsonStr.encode('utf-8')),
                                      create=True,
                                      truncate=True)
        log.info(response)
    elif mode == "read":
        response = client.files.read("/graph.json")
        log.info(response.decode())
    elif mode == "write":
        jsonData = json.loads(
            client.files.read("/graph.json").decode('utf-8'))
        if len(jsonNode) > 0:
            log.info("Appending node: %s", jsonNode)
            jsonData["nodes"].append(jsonNode)

        if len(jsonRelationship) > 0:
            log.info("Appending relationship: %s", jsonRelationship)
            jsonData["edges"].append(jsonRelationship)

        jsonStr = json.dumps(jsonData)
        log.info("Writing updated graph content: %s", jsonStr)
        response = client.files.write("/graph.json",
                                      io.BytesIO(jsonStr.encode('utf-8')),
                                      create=True,
                                      truncate=True)
        log.info("Response from IPFS File API Client: %s", response)

    endtime = datetime.utcnow()
    log.info("Done modifying graph file. Execution completed in %s",
             endtime - starttime)
