'''
Copyright 2021 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

Author : sgeary  
Created On : Wed Oct 06 2021
File : report_data.py
'''
import logging
import os
import sys
from collections import OrderedDict
from datetime import datetime, timezone

from maven_release_date import get_maven_release_date

import report_data_db

logger = logging.getLogger(__name__)
logging.getLogger("urllib3").setLevel(logging.WARNING)  # Disable logging for requests module


#-------------------------------------------------------------------#
def is_maven_component(component_url):
    """
    Check if component URL appears to be from a Maven repository.
    
    Args:
        component_url: URL of the component
        
    Returns:
        bool: True if component appears to be from Maven repository
    """
    if not component_url:
        return False
    
    maven_indicators = [
        'maven.org',
        'repo1.maven.org',
        '/maven2/',
        'jcenter.bintray.com',
        'repository.jboss.org',
        'repo.maven.apache.org',
        'central.maven.org'
    ]
    
    return any(indicator in component_url.lower() for indicator in maven_indicators)


#-------------------------------------------------------------------#
def get_component_release_date(component_url, component_version, db_release_date):
    """
    Get component release date, trying Maven first then falling back to database.
    
    Args:
        component_url: URL of the component
        component_version: Version string
        db_release_date: Release date from database (can be None)
        
    Returns:
        str: Release date in YYYY-MM-DD format or "Unknown"
    """
    # Log the input parameters for debugging
    logger.info(f"get_component_release_date called: URL={component_url}, Version={component_version}, DB_Date={db_release_date}")
    
    # Try Maven fetch if it's a Maven component
    if is_maven_component(component_url) and component_version:
        logger.info(f"Component identified as Maven: {component_url}")
        try:
            maven_date = get_maven_release_date(component_url, component_version)
            if maven_date:
                logger.info(f"✓ Maven release date found: {maven_date} for {component_url} v{component_version}")
                return maven_date
            else:
                logger.warning(f"✗ Maven release date returned None for {component_url} v{component_version}")
        except Exception as e:
            logger.error(f"✗ Maven release date fetch failed for {component_url}: {e}")
    else:
        if not is_maven_component(component_url):
            logger.debug(f"Component NOT identified as Maven: {component_url}")
        if not component_version:
            logger.debug(f"Component version is empty for: {component_url}")
    
    # Fallback to database release date
    if db_release_date:
        logger.info(f"Using database release date: {db_release_date}")
        # Convert database date format if needed
        if isinstance(db_release_date, str):
            # Strip timestamp if present (e.g., "2009-10-26T14:36" -> "2009-10-26")
            if 'T' in db_release_date:
                db_release_date = db_release_date.split('T')[0]
            
            try:
                # Try parsing various date formats
                for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%d-%m-%Y', '%m/%d/%Y'):
                    try:
                        dt = datetime.strptime(db_release_date, fmt)
                        return dt.strftime('%Y-%m-%d')
                    except ValueError:
                        continue
                # If no format matched, return as is
                return db_release_date
            except:
                return db_release_date
        
        # Handle datetime object from database
        if hasattr(db_release_date, 'strftime'):
            return db_release_date.strftime('%Y-%m-%d')
        
        # Convert to string and strip timestamp if present
        date_str = str(db_release_date)
        if 'T' in date_str:
            date_str = date_str.split('T')[0]
        if ' ' in date_str:  # Handle "2009-10-26 14:36:00" format
            date_str = date_str.split(' ')[0]
        
        return date_str
    
    logger.warning(f"No release date found - returning 'Unknown'")
    return "Unknown"


#-------------------------------------------------------------------#
def gather_data_for_report(baseURL, projectID, authToken, reportData):
    logger.info("Entering gather_data_for_report")

    # Parse report options
    reportOptions = reportData["reportOptions"]
    includeChildProjects = reportOptions["includeChildProjects"]  # True/False

    projectList = [] # List to hold parent/child details for report
    inventoryData = {}  # Create a dictionary containing the inventory data using inventoryID as keys
    projectData = {} # Create a dictionary containing the project level summary data using projectID as keys
    licenseDetails = {} # Dictionary to store license details to avoid multiple lookups for same id
    applicationDetails = {} # Dictionary to allow a project to be mapped to an application name/version

    project_Name = report_data_db.get_projects_data(projectID)
    if includeChildProjects:
        projectList = report_data_db.get_child_projects(projectID)
    else:
        projectList = []
        projectList.append(projectID)
    
    topLevelProjectName = project_Name

    # Get the list of parent/child projects start at the base project
    if includeChildProjects:
        projectHierarchy = report_data_db.get_project_hierarchy(projectID)
        # Convert hierarchy to flat list with parent-child relationships
        if baseURL is None:
            baseURL = "http://localhost:8888"
        flatProjectList = build_project_list_from_hierarchy(projectHierarchy, baseURL)
    else:
        # For top-level only, create simple hierarchy and flat list
        projectHierarchy = {
            'id': projectID,
            'name': project_Name,
            'childProject': []
        }
        if baseURL is None:
            baseURL = "http://localhost:8888"
        # Create flat list with only the top-level project
        flatProjectList = [{
            'projectID': str(projectID),
            'parent': '#',
            'projectName': project_Name,
            'projectLink': f"{baseURL}/codeinsight/FNCI#myprojectdetails/?id={projectID}&tab=projectInventory",
            'inventoryLinkBase': f"{baseURL}/codeinsight/FNCI#myprojectdetails/?id={projectID}&tab=projectInventory&pinv=",
            'applicationNameVersion': project_Name
        }]
    
    projectInventoryCount = {}

    #  Gather the details for each project and summerize the data
    for project in projectList:

        projectID = project
        projectName = report_data_db.get_projects_data(projectID)
        if baseURL is None:
            baseURL = "http://localhost:8888"
        projectLink= f"{baseURL}/codeinsight/FNCI#myprojectdetails/?id={projectID}&tab=projectInventory"

        # Fetch inventory data
        inventoryItems = report_data_db.get_inventory_data(projectID)
        if inventoryItems is None:
            inventoryItems = []

        # Fetch custom inventory data
        inventoryItemsCustom = report_data_db.get_inventory_data_custom(projectID)

        # Merge using ID_ as the key
        inventory_dict = {item['inventoryId']: item for item in inventoryItems}

        # Update or add items from inventoryItemsCustom
        for item in inventoryItemsCustom:
            inventory_dict[item['inventoryId']] = item

        # Convert back to list
        inventoryItems = list(inventory_dict.values())

        
        if not inventoryItems:
            logger.warning("    Project contains no inventory items")
            print("Project contains no inventory items.")

        # Create empty dictionary for project level data for this project
        projectData[projectName] = {}
        projectInventoryCount[projectName] = len(inventoryItems)

        for inventoryItem in inventoryItems:

            inventoryID = inventoryItem["inventoryId"]
            inventoryItemName = inventoryItem["inventoryItemName"]
            componentName = inventoryItem["componentName"]
            componentVersionName = inventoryItem["componentVersionName"]
            if inventoryItem.get("spdxIdentifier") and inventoryItem["spdxIdentifier"].strip():
                selectedLicenseName = inventoryItem["spdxIdentifier"].strip()
            elif inventoryItem.get("spdxLicName") and inventoryItem["spdxLicName"].strip():
                selectedLicenseName = inventoryItem["spdxLicName"].strip()
            else:
                selectedLicenseName = inventoryItem.get("selectedLicenseName", "")
                if selectedLicenseName and selectedLicenseName.strip():
                    selectedLicenseName = selectedLicenseName.strip()
                    if selectedLicenseName == "I don't know":
                        selectedLicenseName = ""
                else:
                    selectedLicenseName = ""

            selectedLicenseUrl = inventoryItem["licenseUrl"]
            componentUrl = inventoryItem["componentUrl"]
            dbReleaseDate = inventoryItem.get("releaseDate")
            
            # If there is no component URL set it to blank
            if componentUrl is None:
                componentUrl = ""
            
            # Get release date (Maven first, then database)
            releaseDate = get_component_release_date(componentUrl, componentVersionName, dbReleaseDate)
            
            # If there is no specific version just leave it blank
            if componentVersionName == None:
                componentVersionName = ""

            # If there is no license URL set it to blank
            if selectedLicenseUrl is None:
                selectedLicenseUrl = ""

            inventoryLink = baseURL + "/codeinsight/FNCI#myprojectdetails/?id=" + str(projectID) + "&tab=projectInventory&pinv=" + str(inventoryID)


            # Store the data for the inventory item for reporting
            inventoryData[inventoryID] = {
                "projectName" : projectName,
                "inventoryItemName" : inventoryItemName,
                "componentName" : componentName,
                "componentVersionName" : componentVersionName,
                "selectedLicenseName" : selectedLicenseName,
                "componentUrl" : componentUrl,
                "selectedLicenseUrl" : selectedLicenseUrl,
                "inventoryLink" : inventoryLink,
                "releaseDate" : releaseDate,
                "projectLink" : projectLink
            }

            projectData[projectName]["projectLink"] = projectLink

    # Sort the inventory data by Component Name / Component Version / Selected License Name
    sortedInventoryData = OrderedDict(sorted(inventoryData.items(), key=lambda x: (x[1]['componentName'],  x[1]['componentVersionName'], x[1]['selectedLicenseName'])  ) )

    # Build up the data to return for the report
    reportData["projectHierarchy"] = projectHierarchy
    reportData["topLevelProjectName"] = topLevelProjectName
    reportData["inventoryData"] = sortedInventoryData
    reportData["projectList"] = projectList
    reportData["flatProjectList"] = flatProjectList
    reportData["reportOptions"] = reportOptions
    reportData["projectInventoryCount"] = projectInventoryCount
    reportData["applicationDetails"] = applicationDetails

    return reportData


def build_project_list_from_hierarchy(projectHierarchy, baseURL, parent_id='#'):
    """
    Convert hierarchical project structure to flat list with parent-child relationships.
    
    Args:
        projectHierarchy: Hierarchical dict with 'id', 'name', 'childProject' keys
        baseURL: Base URL for creating project links
        parent_id: Parent project ID (default '#' for root)
        
    Returns:
        list: Flat list of project dictionaries with parent references
    """
    project_list = []
    
    def traverse_hierarchy(node, parent):
        # Create project entry for current node
        project_id = str(node['id'])
        project_name = node['name']
        
        project_entry = {
            'projectID': project_id,
            'parent': parent,
            'projectName': project_name,
            'projectLink': f"{baseURL}/codeinsight/FNCI#myprojectdetails/?id={project_id}&tab=projectInventory",
            'inventoryLinkBase': f"{baseURL}/codeinsight/FNCI#myprojectdetails/?id={project_id}&tab=projectInventory&pinv=",
            'applicationNameVersion': project_name
        }
        
        project_list.append(project_entry)
        
        # Process child projects
        if 'childProject' in node and node['childProject']:
            for child in node['childProject']:
                traverse_hierarchy(child, project_id)
    
    # Start traversal from root
    traverse_hierarchy(projectHierarchy, parent_id)
    
    return project_list


#----------------------------------------------#
def create_project_hierarchy(project, parentID, projectList, baseURL):
    logger.debug("Entering create_project_hierarchy.")
    logger.debug("    Project Details: %s" %project)

    # Are there more child projects for this project?
    if len(project["childProject"]):

        # Sort by project name of child projects
        for childProject in sorted(project["childProject"], key = lambda i: i['name'] ) :

            uniqueProjectID = str(parentID) + "-" + str(childProject["id"])
            nodeDetails = {}
            nodeDetails["projectID"] = childProject["id"]
            nodeDetails["parent"] = parentID
            nodeDetails["uniqueID"] = uniqueProjectID
            nodeDetails["projectName"] = childProject["name"]
            nodeDetails["projectLink"] = baseURL + "/codeinsight/FNCI#myprojectdetails/?id=" + str(childProject["id"]) + "&tab=projectInventory"

            projectList.append( nodeDetails )

            create_project_hierarchy(childProject, uniqueProjectID, projectList, baseURL)

    return projectList