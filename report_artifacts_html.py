'''
Copyright 2021 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

Author : sgeary  
Created On : Wed Oct 27 2021
File : report_artifacts_html.py
'''
import logging
import os
import base64

import _version

logger = logging.getLogger(__name__)


#------------------------------------------------------------------#
def generate_html_report(reportData):
    logger.info("    Entering generate_html_report")

    reportName = reportData["reportName"]
    projectName = reportData["topLevelProjectName"]
    reportFileNameBase = reportData["reportFileNameBase"]
    reportTimeStamp =  reportData["reportTimeStamp"] 
    inventoryData = reportData["inventoryData"]
    projectList = reportData["flatProjectList"]
    reportOptions = reportData["reportOptions"]
    projectInventoryCount = reportData["projectInventoryCount"]
    applicationDetails = projectName
 
    scriptDirectory = os.path.dirname(os.path.realpath(__file__))
    cssFile =  os.path.join(scriptDirectory, "common/branding/css/revenera_common.css")
    logoImageFile =  os.path.join(scriptDirectory, "common/branding/images/logo_reversed.svg")
    iconFile =  os.path.join(scriptDirectory, "common/branding/images/favicon-revenera.ico")

    #########################################################
    #  Encode the image files
    encodedLogoImage = encodeImage(logoImageFile)
    encodedfaviconImage = encodeImage(iconFile)

    htmlFile = reportFileNameBase + ".html"

    #---------------------------------------------------------------------------------------------------
    # Create a simple HTML file to display
    #---------------------------------------------------------------------------------------------------
    try:
        html_ptr = open(htmlFile, "w", encoding="utf-8")
    except:
        logger.error("Failed to open htmlfile %s:" %htmlFile)
        raise

    html_ptr.write("<html>\n") 
    html_ptr.write("    <head>\n")

    html_ptr.write("        <!-- Required meta tags --> \n")
    html_ptr.write("        <meta charset='utf-8'>  \n")
    html_ptr.write("        <meta name='viewport' content='width=device-width, initial-scale=1, shrink-to-fit=no'> \n")

    html_ptr.write(''' 
        <link rel="stylesheet" href="https://stackpath.bootstrapcdn.com/bootstrap/4.5.1/css/bootstrap.min.css" integrity="sha384-VCmXjywReHh4PwowAiWNagnWcLhlEJLA5buUprzK8rxFgeH0kww/aWY76TfkUoSX" crossorigin="anonymous">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/twitter-bootstrap/4.1.3/css/bootstrap.css">
        <link rel="stylesheet" href="https://cdn.datatables.net/1.10.21/css/dataTables.bootstrap4.min.css">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/jstree/3.2.1/themes/default/style.min.css">
    ''')


    html_ptr.write("        <style>\n")

    # Add the contents of the css file to the head block
    try:
        f_ptr = open(cssFile, encoding="utf-8")
        for line in f_ptr:
            html_ptr.write("            %s" %line)
        f_ptr.close()
    except:
        logger.error("Unable to open %s" %cssFile)
        print("Unable to open %s" %cssFile)

    # Add custom styles for date filters
    html_ptr.write("""
            .date-filter-container {
                margin: 20px auto;
                padding: 20px;
                background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                border-radius: 8px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                max-width: 90%;
                width: 90%;
            }
            .date-filter-container h5 {
                margin-bottom: 15px;
                color: #007600;
                font-weight: 600;
                text-align: center;
            }
            .filter-buttons-row {
                display: flex;
                flex-wrap: wrap;
                justify-content: center;
                gap: 10px;
                margin-bottom: 15px;
            }
            .filter-btn {
                min-width: 150px;
                padding: 8px 16px;
                font-size: 14px;
                border-radius: 4px;
                transition: all 0.3s ease;
            }
            .filter-btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 8px rgba(0,0,0,0.2);
            }
            .btn-green {
                background-color: #007600;
                border-color: #007600;
                color: white;
            }
            .btn-green:hover {
                background-color: #005500;
                border-color: #005500;
                color: white;
            }
            .custom-range-section {
                display: flex;
                flex-wrap: wrap;
                justify-content: center;
                align-items: center;
                gap: 10px;
                padding: 15px;
                background-color: white;
                border-radius: 6px;
                margin-top: 10px;
            }
            .custom-range-section label {
                font-weight: 600;
                color: #34495e;
                margin: 0;
            }
            .custom-range-section input[type="date"] {
                width: 160px;
                padding: 6px 12px;
                border: 1px solid #ced4da;
                border-radius: 4px;
            }
            .custom-range-section .range-separator {
                font-weight: 500;
                color: #7f8c8d;
            }
            @media (max-width: 768px) {
                .filter-btn {
                    min-width: 120px;
                    font-size: 12px;
                }
                .custom-range-section {
                    flex-direction: column;
                }
                .custom-range-section input[type="date"] {
                    width: 100%;
                }
            }
    """)

    html_ptr.write("        </style>\n")  

    html_ptr.write("    	<link rel='icon' type='image/png' href='data:image/png;base64, {}'>\n".format(encodedfaviconImage.decode('utf-8')))
    html_ptr.write("        <title>%s</title>\n" %(reportName))
    html_ptr.write("    </head>\n") 

    html_ptr.write("<body>\n")
    html_ptr.write("<div class=\"container-fluid\">\n")

    #---------------------------------------------------------------------------------------------------
    # Report Header
    #---------------------------------------------------------------------------------------------------
    html_ptr.write("<!-- BEGIN HEADER -->\n")
    html_ptr.write("<div class='header'>\n")
    html_ptr.write("  <div class='logo'>\n")
    html_ptr.write("    <img src='data:image/svg+xml;base64,{}' style='height: 5%;'>\n".format(encodedLogoImage.decode('utf-8')))
    html_ptr.write("  </div>\n")
    html_ptr.write("<div class='report-title'>%s</div>\n" %reportName)
    html_ptr.write("</div>\n")
    html_ptr.write("<!-- END HEADER -->\n")

    #---------------------------------------------------------------------------------------------------
    # Body of Report
    #---------------------------------------------------------------------------------------------------
    html_ptr.write("<!-- BEGIN BODY -->\n")  

    # If there is some sort of hierarchy then show project hierarchy
    if len(projectList) > 1:

        html_ptr.write("<hr class='small'>\n")

        #  Create table to hold the project hierarchy
        html_ptr.write("<table id='projectSummary' class='table' style='width:90%'>\n")
        html_ptr.write("    <thead>\n")
        html_ptr.write("        <tr>\n")
        html_ptr.write("            <th colspan='8' class='text-center'><h4>%s - Project Hierarchy</h4></th>\n" %(applicationDetails) )
        html_ptr.write("        </tr>\n") 
        html_ptr.write("    </thead>\n")
        html_ptr.write("</table>\n")

        html_ptr.write("<div class='container'>\n")
        html_ptr.write("    <div class='row'>\n")
        html_ptr.write("        <div class='col-sm'>\n")
        html_ptr.write("<h6 class='gray' style='padding-top: 10px;'><center>Project Hierarchy</center></h6>") 
        html_ptr.write("            <div id='project_hierarchy'></div>\n")
        html_ptr.write("        </div>\n")
        html_ptr.write("    </div>\n")
        html_ptr.write("</div>\n")

        html_ptr.write("<hr class='small'>")
 
    html_ptr.write("<table id='inventoryData' class='table table-hover table-sm row-border' style='width:90%'>\n")

    html_ptr.write("    <thead>\n")
    html_ptr.write("        <tr>\n")
    html_ptr.write("            <th colspan='9' class='text-center'><p style='font-size:24px'>Software Bill of Materials</p>\n") 
    html_ptr.write("            <p style='font-size:16px'>%s</p></th>\n" %(applicationDetails))
    html_ptr.write("        </tr>\n")
    # Date Filter Section inside table header
    html_ptr.write("        <tr>\n")
    html_ptr.write("            <th colspan='9' style='padding: 0; border: none;'>\n")
    html_ptr.write("                <div class='date-filter-container'>\n")
    html_ptr.write("                    <h5>Filter Components by Release Date</h5>\n")
    html_ptr.write("                    <div class='filter-buttons-row'>\n")
    html_ptr.write("                        <button class='btn btn-green filter-btn' onclick='filterByAge(1)'>Older than 1 Year</button>\n")
    html_ptr.write("                        <button class='btn btn-green filter-btn' onclick='filterByAge(2)'>Older than 2 Years</button>\n")
    html_ptr.write("                        <button class='btn btn-green filter-btn' onclick='filterByAge(3)'>Older than 3 Years</button>\n")
    html_ptr.write("                        <button class='btn btn-secondary filter-btn' onclick='clearDateFilter()'>Clear Filter</button>\n")
    html_ptr.write("                    </div>\n")
    html_ptr.write("                    <div class='custom-range-section'>\n")
    html_ptr.write("                        <label>Custom Date Range:</label>\n")
    html_ptr.write("                        <input type='date' id='startDate' class='form-control' placeholder='Start Date' />\n")
    html_ptr.write("                        <span class='range-separator'>to</span>\n")
    html_ptr.write("                        <input type='date' id='endDate' class='form-control' placeholder='End Date' />\n")
    html_ptr.write("                        <button class='btn btn-green filter-btn' onclick='filterByCustomRange()'>Apply Range</button>\n")
    html_ptr.write("                    </div>\n")
    html_ptr.write("                </div>\n")
    html_ptr.write("            </th>\n")
    html_ptr.write("        </tr>\n") 
    html_ptr.write("        <tr>\n")
    
    if len(projectList) > 1: 
        html_ptr.write("            <th style='width: 20%' class='text-center'>PROJECT</th>\n") 

    html_ptr.write("            <th style='width: 15%' class='text-center'>COMPONENT</th>\n")
    html_ptr.write("            <th style='width: 10%' class='text-center'>VERSION</th>\n")
    html_ptr.write("            <th style='width: 15%' class='text-center'>LICENSE</th>\n") 
    html_ptr.write("            <th style='width: 10%' class='text-center'>RELEASE DATE</th>\n")

    html_ptr.write("        </tr>\n")
    html_ptr.write("    </thead>\n")  
    html_ptr.write("    <tbody>\n")  


    ######################################################
    # Cycle through the inventory to create the 
    # table with the results
    for inventoryID in inventoryData:

        projectName = inventoryData[inventoryID]["projectName"]
        componentName = inventoryData[inventoryID]["componentName"]
        componentUrl = inventoryData[inventoryID]["componentUrl"]
        componentVersionName = inventoryData[inventoryID]["componentVersionName"]
        selectedLicenseName = inventoryData[inventoryID]["selectedLicenseName"]
        selectedLicenseUrl = inventoryData[inventoryID]["selectedLicenseUrl"]
        releaseDate = inventoryData[inventoryID]["releaseDate"]

        logger.debug("            Project Name:  %s   Component %s" %(projectName, componentName))

        html_ptr.write("        <tr> \n")
        if len(projectList) > 1:
            html_ptr.write("            <td class='text-left'>%s</td>\n" %(projectName))

        #  Is there a valid URL to link to?
        if componentUrl == "N/A" or componentUrl == "":
            html_ptr.write("            <td class='text-left'>%s</td>\n" %(componentName))
        else:
            html_ptr.write("            <td class='text-left'><a href='%s' target='_blank'>%s</a></td>\n" %(componentUrl, componentName))

        html_ptr.write("            <td class='text-left'>%s</td>\n" %(componentVersionName))

        #  Is there a valid URL to link to?
        if selectedLicenseUrl == "":
            html_ptr.write("            <td class='text-left'>%s</td>\n" %(selectedLicenseName))
        else:
            html_ptr.write("            <td class='text-left'><a href='%s' target='_blank'>%s</a></td>\n" %(selectedLicenseUrl, selectedLicenseName))

        # Release date column with data attribute for filtering
        html_ptr.write("            <td class='text-left' data-order='%s'>%s</td>\n" %(releaseDate, releaseDate))

        html_ptr.write("        </tr>\n") 
        
    html_ptr.write("    </tbody>\n")
    html_ptr.write("</table>\n")  

    html_ptr.write("<!-- END BODY -->\n")  

    html_ptr.write("</div>\n")

    #---------------------------------------------------------------------------------------------------
    # Add javascript 
    #---------------------------------------------------------------------------------------------------

    html_ptr.write('''
    <script src="https://code.jquery.com/jquery-3.5.1.min.js"></script>
    <script src="https://cdn.datatables.net/1.10.21/js/jquery.dataTables.min.js"></script>  
    <script src="https://cdn.datatables.net/1.10.21/js/dataTables.bootstrap4.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/jstree/3.3.10/jstree.min.js"></script>
    ''')

    html_ptr.write("<script>\n")
    
    # Logic for datatable for inventory details
    if len(projectList) > 1:
        # The project names are included so the component is column 1
        sortByColumn = 1
        releaseDateColumn = 4
    else:
        # Components are the first column
        sortByColumn = 0
        releaseDateColumn = 3
    
    add_inventory_datatable(html_ptr, sortByColumn, releaseDateColumn)

    if len(projectList) > 1:
        # Add the js for the project hierarchy tree
        generate_project_hierarchy_tree(html_ptr, projectList, projectInventoryCount)

    html_ptr.write("</script>\n")

    html_ptr.write("</body>\n") 
    html_ptr.write("</html>\n") 
    html_ptr.close() 

    logger.info("    Exiting generate_html_report")
    return htmlFile


####################################################################
def encodeImage(imageFile):

    #############################################
    # Create base64 variable for branding image
    try:
        with open(imageFile,"rb") as image:
            encodedImage = base64.b64encode(image.read())
            return encodedImage
    except:
        logger.error("Unable to open %s" %imageFile)
        raise


#----------------------------------------------------------------------------------------#
def add_inventory_datatable(html_ptr, sortByColumn, releaseDateColumn):
    # Add the js for inventory datatable with date filtering
    html_ptr.write(f'''

        var inventoryTable;
        var releaseDateColumn = {releaseDateColumn};
        
        $(document).ready(function (){{
            inventoryTable = $('#inventoryData').DataTable({{
                "order": [ {sortByColumn}, 'asc' ],
                "lengthMenu": [ [25, 50, 100, -1], [25, 50, 100, "All"] ],
            }});
        }});

        // Filter by age in years
        function filterByAge(years) {{
            var cutoffDate = new Date();
            cutoffDate.setFullYear(cutoffDate.getFullYear() - years);
            var cutoffStr = cutoffDate.toISOString().split('T')[0];
            
            $.fn.dataTable.ext.search.pop(); // Remove previous custom search
            $.fn.dataTable.ext.search.push(
                function(settings, data, dataIndex) {{
                    var releaseDate = data[releaseDateColumn];
                    if (releaseDate === 'Unknown') return false;
                    return releaseDate < cutoffStr;
                }}
            );
            inventoryTable.draw();
        }}

        // Clear date filter
        function clearDateFilter() {{
            $.fn.dataTable.ext.search.pop();
            inventoryTable.draw();
        }}

        // Filter by custom date range
        function filterByCustomRange() {{
            var startDate = document.getElementById('startDate').value;
            var endDate = document.getElementById('endDate').value;
            
            if (!startDate || !endDate) {{
                alert('Please select both start and end dates');
                return;
            }}
            
            $.fn.dataTable.ext.search.pop(); // Remove previous custom search
            $.fn.dataTable.ext.search.push(
                function(settings, data, dataIndex) {{
                    var releaseDate = data[releaseDateColumn];
                    if (releaseDate === 'Unknown') return false;
                    return releaseDate >= startDate && releaseDate <= endDate;
                }}
            );
            inventoryTable.draw();
        }}
    ''')    


#----------------------------------------------------------------------------------------#
def generate_project_hierarchy_tree(html_ptr, projectHierarchy, projectInventoryCount):
    logger.info("    Entering generate_project_hierarchy_tree")

    html_ptr.write('''var hierarchy = [\n''')

    for project in projectHierarchy:

        inventoryCount = projectInventoryCount[project["projectName"]]

        # is this the top most parent or a child project with a parent
        if "uniqueID" in project:
            projectIdentifier = project["uniqueID"]
        else:
            projectIdentifier = project["projectID"]

        html_ptr.write('''{
            'id': '%s', 
            'parent': '%s', 
            'text': '%s',
            'a_attr': {
                'href': '%s'
            }
        },\n'''  %(projectIdentifier, project["parent"], project["applicationNameVersion"] + " (" + str(inventoryCount) + " items)" , project["projectLink"]))

    html_ptr.write('''\n]''')

    html_ptr.write('''

        $('#project_hierarchy').jstree({ 'core' : {
            'data' : hierarchy
        } });

        $('#project_hierarchy').on('ready.jstree', function() {
            $("#project_hierarchy").jstree("open_all");               

        $("#project_hierarchy").on("click", ".jstree-anchor", function(evt)
        {
            var link = $(evt.target).attr("href");
            window.open(link, '_blank');
        });

        });

    ''' )
