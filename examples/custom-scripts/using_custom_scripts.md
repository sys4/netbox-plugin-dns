# Using Custom Scripts with NetBox DNS
This directory contains some sample scripts that can be used for various purposes in combination with the data in NetBox DNS.

> [!WARNING]
> This is **not** production quality code. It does not contain proper error handling and is only very superficially tested. Using it in production will potentially lead to data loss or corruption. The code is meant to serve as an example for users' own development and it's entirely within the users' responsibility to ensure the integrity and correctness of their data.

## Importing Zones via AXFR
A discussion at FOSDEM 2025 led to the development of the `AXFR_Importer.py` script.

The general idea is that it might be desirable to import a zone from another name server into NetBox DNS. This is mainly thought as a migration tool for the initial provisioning of NetBox DNS with existing data, but other uses of this technique may be desired.

The script takes some parameters to run, mainly the name of the zone to import, the view to import it to, the connection data for the source name server and, optionally, a TSIG key for authentication of the zone transfer.

![Import Zone via AXFR](images/AXFRImporterParameters.png)

* **View**: The NetBox DNS view for the zone to be imported.
* **Zone**: The name of the zone to import. This is also the name the zone will get in NetBox DNS. The example import script does not support updating an existing zone; it is therefore essential that the zone does not exist in NetBox DNS when running an import.
* **Nameserver**: The IP address (not the host name) of the source name server.
* **TSIG Key Name**: The name of an optional TSIG key used to authenticate against the source name server.
* **TSIG Key**: The TSIG key to use for authentication.
* **TSIG Key Algorithm**: The algorithm to be used with the TSIG key.
* **Relativize Names**: A flag that determine whether to use relative names in record values or not. Some fields, such as SOA RNAME, and nameserver names, will always be represented absolute values regardless of this setting.
* **Disable PTR**: If this flag is set, address records (`A` and `AAAA`) will not automatically create PTR records even if the matching reverse zone exists.

Upon successful execution, the script should have the following result:

* Objects for all name servers referenced in SOA MNAME or NS records will be created in NetBox DNS if they don't exist yet
* The Zone will be created and all SOA fields will be populated from the source zone's SOA record.
* All records present in the source zone will be created, with the exception of the following record types: `SOA`, `NSEC3`, `NSEC3PARAM`, `CDS`, `RRSIG`, and BIND RR type 65534.

## Importing Zones from Zone Files
Another way of importing zones into NetBox DNS that is often requested is to import them from existing master zone files.

An approach to do this is to use the included script `ZoneFile_Importer.py`. After adding this script to NetBox, zone files can be used to populate new zones.

![Import Zone from a Zone File](images/ZoneFileImporterParameters.png)

* **View**: The NetBox DNS view for the zone to be imported.
* **Zone**: The name of the zone to import. This is also the name the zone will get in NetBox DNS. The example import script does not support updating an existing zone; it is therefore essential that the zone does not exist in NetBox DNS when running an import.
* **Zone File**: The zone file to be used to import zone data from. When run from the GUI, select a file reachable from the client to upload to NetBox.
* **Relativize Names**: A flag that determine whether to use relative names in record values or not. Some fields, such as SOA RNAME, and nameserver names, will always be represented absolute values regardless of this setting.
* **Disable PTR**: If this flag is set, address records (`A` and `AAAA`) will not automatically create PTR records even if the matching reverse zone exists.

Upon successful execution, the script should have the following result:

* Objects for all name servers referenced in SOA MNAME or NS records will be created in NetBox DNS if they don't exist yet
* The Zone will be created and all SOA fields will be populated from the source zone's SOA record.
* All records present in the source zone will be created, with the exception of the following record types: `SOA`, `NSEC3`, `NSEC3PARAM`, `CDS`, `RRSIG`, and BIND RR type 65534.

A different approach to the task of importing data from existing zones has been implemented by Matt Kollross (@kollross) and made available, together with some other useful tools he implemented for NetBox and NetBox DNS, in [this GitHub repository](https://github.com/ncsa/neteng-netbox-tools).

## <a name="zone_export"></a>Exporting Zone Files from NetBox DNS
One request that was formulated in [NetBox DNS issue #8](https://github.com/peteeckel/netbox-plugin-dns/issues/8) concerns the export of zone data as zone files.

The supplied script `ZoneFile_Exporter.py` can be used to export master zone files from zones in NetBox DNS. After installing the script in NetBox, it can be executed from the GUI.

![Export Zone to a Zone File](images/ZoneFileExporterParameters.png)

* **View**: If a view is selected in this field, only zones in the view that was specified are exported. Otherwise, the export will not be limited to a specific view.
* **Zone**: If a zone is selected in this field, only the specified zone will be exported. Otherwise, all zones are exported, with the limitations of the above "View" selection observed.
* **Export Path**: The base path within the file system on the NetBox node where the export takes place. This directory must be writable for the NetBox user. By default, the subdirectory `netbox-dns-exporter` under the home directory of the NetBox user is used.
* **Zone File Name Template**: A Jinja template for the file names that are used for the zone export. If this templates contains directory separators, the directory structure will be created according to the template. By default, a subdirectory for each view will be created with the zone files below it, using the zone name with an appended `.db` as the file name.
* **Remove existing data**: If selected, all data from the export directory before starting the export will be deleted. This is a means to ensure that zone files for zones that have been deactivated or deleted are not retained from previous exports.

## Applying Tenancy to Managed Records
Tenancy is a concept that is highly dependent on organisational processes within in the environment in which NetBox is used. As a result, it is challenging to implement a generic functionality that applies tenancy to objects created by NetBox DNS like `NS` or `SOA` records for zones or `PTR` records for address records. For this reason, the standard implementation of NetBox DNS does not apply tenancy to such objects and does not make any assumptions about whether or not tenancy should be applied to them.

In the concrete case, however, it may be desirable to apply tenancy to such objects, see for example discussion [#247](https://github.com/peteeckel/netbox-plugin-dns/discussions/247) in  GitHub.

The example custom scripts, 'RecordTenancySynchronizer' and 'IPAddressTenancySynchronizer', located in the 'examples' directory, can be used as a basis for developing similar scripts demonstrating how this functionality can be implemented.

The preparation and installation of the custom scripts follows a similar process to that described for the [Zone Export](#zone_export) script. However, these scripts are not used directly as in [Running the Exporter Script](#run_export_script), but instead the scripts are used as actions for NetBox event rules, and so there is no need to create a user for running the scripts.

### Checking the Installation of the Tenancy Scripts
If the scripts have been successfully installed, they are listed under 'Customization'/'Scripts' like this:

![Tenancy Scripts](images/TenancyScriptsMenu.png)

### Creating Event Rules
The next step is to create event rules in the NetBox GUI. To do this, navigate to 'Operations'/'Event Rules' and klick on 'Add'. In the following form, enter a name for the new event rule, then select 'NetBox DNS Record' as the object type and 'Creations' and 'Updates' as the events to trigger on.

![Add Tenancy Event Rule](images/TenancyAddEventRule.png)

In the next step, scroll further down and select 'Script' for the action type and the name of the custom script, in this case `RecordTenancySynchronizer`, as the script.

![Add Tenancy Event Action](images/TenancyAddEventAction.png)

It is advisable to define conditions for triggering the scripts in order to prevent unnecessary invocations. Potential conditions for the `RecordTenancySynchronizer` could be:

```json
{
    "and": [
        {
            "attr": "ptr_record",
            "value": null,
            "negate": true
        }
    ]
}
```

For more details on defining conditions, see the [NetBox Documentation](https://demo.netbox.dev/static/docs/reference/conditions/).

The process is analogous for `IPAddressTenancySynchronizer`.

### Verification of Operation
The above configuration should result in the scripts running whenever an address record for which an automatically generated PTR record exists. To verify the execution, navigate to 'Customization'/'Scripts' and select the script. Then, navigate to the 'Jobs' tab:

![Add Tenancy Event Action](images/TenancyJobList.png)

A click on the Job ID in the first column provides more detail:

![Add Tenancy Event Action](images/TenancyJobDetail.png)
