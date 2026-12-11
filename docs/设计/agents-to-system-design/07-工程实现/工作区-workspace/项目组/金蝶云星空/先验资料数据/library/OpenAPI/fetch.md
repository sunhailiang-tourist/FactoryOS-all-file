# 鉴权会话元数据

> login：`http://58.210.201.106:8090/k3cloud/Kingdee.BOS.WebApi.ServicesStub.AuthService.LoginByAppSecret.common.kdsvc`

```json
{
  "Message": null,
  "MessageCode": null,
  "LoginResultType": 1,
  "Context": {
    "UserLocale": "zh-CN",
    "LogLocale": "zh-CN",
    "DBid": "6aa3b518b2ba8b",
    "DatabaseType": 3,
    "SessionId": "1eogoghzvqkrv010z0kuup35",
    "UseLanguages": [
      {
        "LocaleId": 2052,
        "LocaleName": "中文(简体)",
        "Alias": "CN",
        "LicenseType": 0
      }
    ],
    "UserId": 157582,
    "UserName": "王春虹",
    "CustomName": "昆山东部软件科技有限公司",
    "DisplayVersion": "9.0.553.12",
    "DataCenterName": "上海光梭未来",
    "CurrentOrganizationInfo": {
      "ID": 1,
      "AcctOrgType": "1",
      "Name": "上海光梭未来",
      "FunctionIds": [
        101,
        102,
        103,
        104,
        108,
        106,
        107,
        109,
        110,
        111,
        112,
        113,
        114
      ]
    },
    "IsCH_ZH_AutoTrans": false,
    "ClientType": 32,
    "WeiboAuthInfo": {
      "WeiboUrl": null,
      "NetWorkID": null,
      "CompanyNetworkID": null,
      "Account": null,
      "Verify": null,
      "CallbackUrl": null,
      "UserId": null
    },
    "UTimeZone": {
      "OffsetTicks": 288000000000,
      "StandardName": "(UTC+08:00)北京，重庆，香港特别行政区，乌鲁木齐",
      "Id": 230,
      "Number": "1078_SYS",
      "CanBeUsed": true
    },
    "STimeZone": {
      "OffsetTicks": 288000000000,
      "StandardName": "(UTC+08:00)北京，重庆，香港特别行政区，乌鲁木齐",
      "Id": 230,
      "Number": "1078_SYS",
      "CanBeUsed": true
    },
    "GDCID": "",
    "Gsid": "3eef589a06c148e6961",
    "TRLevel": 1,
    "ProductEdition": 1,
    "DataCenterNumber": "100",
    "ContextResultType": 0,
    "TenantId": "",
    "IsDeployAsPublicCloud": false
  },
  "KDSVCSessionId": "b93dafdd-b2b1-4877-a263-507a17695c44",
  "FormId": null,
  "RedirectFormParam": null,
  "FormInputObject": null,
  "ErrorStackTrace": null,
  "Lcid": 0,
  "CustomParam": {
    "FChkGUIOldMainConsle": false,
    "FChkEnabledSeqReq": false,
    "FIsDisabledGridRowCopy": false,
    "FIsDisabledCellSection": false,
    "FFieldDisabledShowBorder": false,
    "FListQuickFilterBackOld": false,
    "FImgFileCompress": false,
    "FSystemTipsRule": "",
    "FUnAllowTableColumnAutoHidden": false,
    "FChkToolBarFontLargeMode": false,
    "FUnChkEnabledSeqReq": false,
    "FCloseLRTips": false,
    "GlobalWatermarkConfigStr": "eyJ3aWR0aCI6MzAwLCJoZWlnaHQiOjE2MCwiYW5nbGUiOi0xNSwid2F0ZXJtYXJrdGV4dCI6IiAiLCJsaWN0ZXh0IjoiIiwib3BhY2l0eSI6MC4xLCJmb250ZmFtaWx5IjoiTWljcm9zb2Z0IFlhSGVpIiwiZm9udHNpemUiOjE0LCJiaWdfZm9udHNpemUiOjE2LCJzaG93dHlwZSI6MH0="
  },
  "KdAccessResult": null,
  "IsSuccessByAPI": true
}
```


---

## 业务对象·物料

# 鉴权抓取（JSON）

> 来源：http://58.210.201.106:8090/k3cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.QueryBusinessInfo.common.kdsvc

```json
{
  "Result": {
    "ResponseStatus": {
      "IsSuccess": true,
      "Errors": [],
      "SuccessEntitys": [],
      "SuccessMessages": [],
      "MsgCode": 0
    },
    "NeedReturnData": {
      "Id": "BD_MATERIAL",
      "Name": [
        {
          "Key": 2052,
          "Value": "物料"
        }
      ],
      "Entrys": [
        {
          "Id": "46866362-be63-4f26-9447-555b4f3d5f32",
          "Key": "FBillHead",
          "Name": [
            {
              "Key": 2052,
              "Value": "物料"
            }
          ],
          "TableName": "T_BD_MATERIAL",
          "ParentKey": null,
          "EntryName": "MATERIAL",
          "EntryPkFieldName": "FMATERIALID",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FDocumentStatus",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "数据状态"
                }
              ],
              "FieldName": "FDOCUMENTSTATUS",
              "PropertyName": "DocumentStatus",
              "FieldType": 167,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 40,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": [
                {
                  "Value": "Z",
                  "Caption": "暂存",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "A",
                  "Caption": "创建",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "B",
                  "Caption": "审核中",
                  "Seq": 3,
                  "Invalid": false
                },
                {
                  "Value": "C",
                  "Caption": "已审核",
                  "Seq": 4,
                  "Invalid": false
                },
                {
                  "Value": "D",
                  "Caption": "重新审核",
                  "Seq": 5,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "Z",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "9"
            },
            {
              "Key": "FForbidStatus",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "禁用状态"
                }
              ],
              "FieldName": "FFORBIDSTATUS",
              "PropertyName": "ForbidStatus",
              "FieldType": 167,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 40,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": [
                {
                  "Value": "A",
                  "Caption": "否",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "B",
                  "Caption": "是",
                  "Seq": 2,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "A",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "9"
            },
            {
              "Key": "FName",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "名称"
                }
              ],
              "FieldName": "FNAME",
              "PropertyName": "Name",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 36,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 255,
              "ConditionType": "0"
            },
            {
              "Key": "FNumber",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "编码"
                }
              ],
              "FieldName": "FNUMBER",
              "PropertyName": "Number",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 80,
              "ConditionType": "0"
            },
            {
              "Key": "FDescription",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "描述"
                }
              ],
              "FieldName": "FDESCRIPTION",
              "PropertyName": "Description",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 36,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 510,
              "ConditionType": "0"
            },
            {
              "Key": "FCreateOrgId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "创建组织"
                }
              ],
              "FieldName": "FCREATEORGID",
              "PropertyName": "CreateOrgId",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 7,
              "MustInput": 1,
              "LookUpObjectFormId": "ORG_Organizations",
              "LookUpObjectID": "3f8da3f4-fe84-4456-9548-7c2c38b7c57f",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,20"
            },
            {
              "Key": "FUseOrgId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "使用组织"
                }
              ],
              "FieldName": "FUSEORGID",
              "PropertyName": "UseOrgId",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 7,
              "MustInput": 1,
              "LookUpObjectFormId": "ORG_Organizations",
              "LookUpObjectID": "3f8da3f4-fe84-4456-9548-7c2c38b7c57f",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,20"
            },
            {
              "Key": "FCreatorId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "创建人"
                }
              ],
              "FieldName": "FCREATORID",
              "PropertyName": "CreatorId",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 17,
              "MustInput": 0,
              "LookUpObjectFormId": "SEC_User",
              "LookUpObjectID": "d629d494-b3a3-489d-97a1-bb79d64171b1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,15"
            },
            {
              "Key": "FModifierId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "修改人"
                }
              ],
              "FieldName": "FMODIFIERID",
              "PropertyName": "ModifierId",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 27,
              "MustInput": 0,
              "LookUpObjectFormId": "SEC_User",
              "LookUpObjectID": "d629d494-b3a3-489d-97a1-bb79d64171b1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,15"
            },
            {
              "Key": "FCreateDate",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "创建日期"
                }
              ],
              "FieldName": "FCREATEDATE",
              "PropertyName": "CreateDate",
              "FieldType": 61,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 26,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "2"
            },
            {
              "Key": "FModifyDate",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "修改日期"
                }
              ],
              "FieldName": "FMODIFYDATE",
              "PropertyName": "ModifyDate",
              "FieldType": 61,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 28,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "2"
            },
            {
              "Key": "FMnemonicCode",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "助记码"
                }
              ],
              "FieldName": "FMNEMONICCODE",
              "PropertyName": "MnemonicCode",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 20,
              "ConditionType": "0"
            },
            {
              "Key": "FSpecification",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "规格型号"
                }
              ],
              "FieldName": "FSPECIFICATION",
              "PropertyName": "Specification",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 36,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 510,
              "ConditionType": "0"
            },
            {
              "Key": "FForbidderId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "禁用人"
                }
              ],
              "FieldName": "FFORBIDDERID",
              "PropertyName": "ForbidderId",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 18,
              "MustInput": 0,
              "LookUpObjectFormId": "SEC_User",
              "LookUpObjectID": "d629d494-b3a3-489d-97a1-bb79d64171b1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,15"
            },
            {
              "Key": "FForbidDate",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "禁用日期"
                }
              ],
              "FieldName": "FFORBIDDATE",
              "PropertyName": "ForbidDate",
              "FieldType": 61,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 4,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "2"
            },
            {
              "Key": "FApproveDate",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "审核日期"
                }
              ],
              "FieldName": "FAPPROVEDATE",
              "PropertyName": "ApproveDate",
              "FieldType": 61,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 4,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "2"
            },
            {
              "Key": "FApproverId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "审核人"
                }
              ],
              "FieldName": "FAPPROVERID",
              "PropertyName": "ApproverId",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 18,
              "MustInput": 0,
              "LookUpObjectFormId": "SEC_User",
              "LookUpObjectID": "d629d494-b3a3-489d-97a1-bb79d64171b1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,15"
            },
            {
              "Key": "FImage1",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "图片(数据库)"
                }
              ],
              "FieldName": "FIMAGE",
              "PropertyName": "Image",
              "FieldType": 34,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 1011,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "380"
            },
            {
              "Key": "FOldNumber",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "旧物料编码"
                }
              ],
              "FieldName": "FOLDNUMBER",
              "PropertyName": "OldNumber",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 80,
              "ConditionType": "0"
            },
            {
              "Key": "FMaterialGroup",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "物料分组"
                }
              ],
              "FieldName": "FMATERIALGROUP",
              "PropertyName": "MaterialGroup",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 33,
              "MustInput": 0,
              "LookUpObjectFormId": "BOS_FORMGROUP",
              "LookUpObjectID": "c492662a-4664-4d59-a057-c11b70f93aae",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": "T_BD_MATERIALGROUP",
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FPLMMaterialId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "PLM物料内码"
                }
              ],
              "FieldName": "FPLMMATERIALID",
              "PropertyName": "PLMMaterialId",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0,13"
            },
            {
              "Key": "FMaterialSRC",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "物料来源"
                }
              ],
              "FieldName": "FMATERIALSRC",
              "PropertyName": "MaterialSRC",
              "FieldType": 167,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "0b4bfce3-800c-4a08-bf72-9a69108967ad",
              "Extends": [
                {
                  "Value": "B",
                  "Caption": "ERP",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "A",
                  "Caption": "PLM",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "B",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FImageFileServer",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "图片(文件服务器)"
                }
              ],
              "FieldName": "FIMAGEFILESERVER",
              "PropertyName": "ImageFileServer",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 60015,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0"
            },
            {
              "Key": "FImgStorageType",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "图片存储类型"
                }
              ],
              "FieldName": "FIMGSTORAGETYPE",
              "PropertyName": "ImgStorageType",
              "FieldType": 167,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "ee54c329-6c22-458e-8af1-2dac5ddb095d",
              "Extends": [
                {
                  "Value": "B",
                  "Caption": "图片(文件服务)",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "A",
                  "Caption": "图片(数据库)",
                  "Seq": 0,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "A",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FIsSalseByNet",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否网销"
                }
              ],
              "FieldName": "FISSALESBYNET",
              "PropertyName": "IsSalseByNet",
              "FieldType": 175,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "False",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsAutoAllocate",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "自动分配"
                }
              ],
              "FieldName": "FISAUTOALLOCATE",
              "PropertyName": "FIsAutoAllocate",
              "FieldType": 175,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FSPUID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "SPU信息"
                }
              ],
              "FieldName": "FSPUID",
              "PropertyName": "FSPUID",
              "FieldType": 127,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_HW_SPUINFO",
              "LookUpObjectID": "00505689-00b6-80d2-11e8-7e94e2cc053e",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FPinYin",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "拼音"
                }
              ],
              "FieldName": "FPINYIN",
              "PropertyName": "FPinYin",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 500,
              "ConditionType": "0"
            },
            {
              "Key": "FDSMatchByLot",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "按批号匹配供需"
                }
              ],
              "FieldName": "FDSMATCHBYLOT",
              "PropertyName": "DSMatchByLot",
              "FieldType": 175,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL_P",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "False",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FForbidReson",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "禁用原因"
                }
              ],
              "FieldName": "FFORBIDREASON",
              "PropertyName": "FORBIDREASON",
              "FieldType": 231,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 36,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0"
            },
            {
              "Key": "FRefStatus",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "已使用"
                }
              ],
              "FieldName": "FREFSTATUS",
              "PropertyName": "RefStatus",
              "FieldType": 175,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL",
              "ElementType": 40,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": [
                {
                  "Value": "1",
                  "Caption": "是",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "0",
                  "Caption": "否",
                  "Seq": 0,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "9"
            },
            {
              "Key": "FIsHandleReserve",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "可手工预留"
                }
              ],
              "FieldName": "FISHANDLERESERVE",
              "PropertyName": "IsHandleReserve",
              "FieldType": 175,
              "EntityKey": "FBillHead",
              "TableName": "T_BD_MATERIAL_P",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "True",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FMulReplaceMaterialId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "销售出库替代物料"
                }
              ],
              "FieldName": "FMULREPLACEMATERIALID",
              "PropertyName": "FMULREPLACEMATERIALID",
              "FieldType": 167,
              "EntityKey": "FBillHead",
              "TableName": "T_SAL_MULMATERIALSALE",
              "ElementType": 24,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_MATERIAL",
              "LookUpObjectID": "624b39cf-5504-42e0-9124-7d75e64a05f1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            }
          ],
          "EntityType": "HeadEntity",
          "SeqFieldKey": null
        },
        {
          "Id": "73c267af-4d8b-47d7-afd1-a1574f3b5e49",
          "Key": "FSubHeadEntity",
          "Name": [
            {
              "Key": 2052,
              "Value": "零售特性"
            }
          ],
          "TableName": "CMK_BD_MATERIAL",
          "ParentKey": null,
          "EntryName": "MaterialCMK",
          "EntryPkFieldName": "FEntryId",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FComTypeId_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "商品类型"
                }
              ],
              "FieldName": "FCOMTYPEID_CMK",
              "PropertyName": "FComTypeId_CMK",
              "FieldType": 127,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_GoodsType",
              "LookUpObjectID": "7427ea16-8c60-825c-11e3-b4bd865fc318",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FBarCodeHeader_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "条码前缀"
                }
              ],
              "FieldName": "FBARCODEHEADER_CMK",
              "PropertyName": "FBarCodeHeader_CMK",
              "FieldType": 231,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0,13"
            },
            {
              "Key": "FGoodBarCode_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "主条形码"
                }
              ],
              "FieldName": "FGOODBARCODE_CMK",
              "PropertyName": "FGoodBarCode_CMK",
              "FieldType": 231,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 100,
              "ConditionType": "0,13"
            },
            {
              "Key": "FComBrandId_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "品牌"
                }
              ],
              "FieldName": "FCOMBRANDID_CMK",
              "PropertyName": "FComBrandId_CMK",
              "FieldType": 127,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_BD_Brand",
              "LookUpObjectID": "005056c0-0008-b415-11e3-e2f1f8b0d012",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FBusinessType_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "经营方式"
                }
              ],
              "FieldName": "FBUSINESSTYPE_CMK",
              "PropertyName": "FBusinessType_CMK",
              "FieldType": 231,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 30,
              "MustInput": 0,
              "LookUpObjectFormId": "BOS_ASSISTANTDATA_SELECT",
              "LookUpObjectID": "0026220efe099ee611e411a932b862d8",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "001",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FSellMethod_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "售卖方式"
                }
              ],
              "FieldName": "FSELLMETHOD_CMK",
              "PropertyName": "FSellMethod_CMK",
              "FieldType": 231,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 30,
              "MustInput": 0,
              "LookUpObjectFormId": "BOS_ASSISTANTDATA_SELECT",
              "LookUpObjectID": "0026220efe099ee611e411a9ea55071a",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FCurrencyId_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "本位币"
                }
              ],
              "FieldName": "FCURRENCYID_CMK",
              "PropertyName": "FCurrencyId_CMK",
              "FieldType": 127,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_Currency",
              "LookUpObjectID": "e406d5f5-2eab-4285-8fca-6b2bca1484a4",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FSaleStatus_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "零售状态"
                }
              ],
              "FieldName": "FSALESTATUS_CMK",
              "PropertyName": "FSaleStatus_CMK",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 40,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": [
                {
                  "Value": "A",
                  "Caption": "正常",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "B",
                  "Caption": "停止销售",
                  "Seq": 0,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "A",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "9"
            },
            {
              "Key": "FPurStatus_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "采购状态"
                }
              ],
              "FieldName": "FPURSTATUS_CMK",
              "PropertyName": "FPurStatus_CMK",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 40,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": [
                {
                  "Value": "A",
                  "Caption": "正常",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "B",
                  "Caption": "停止采购",
                  "Seq": 0,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "A",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "9"
            },
            {
              "Key": "FPurPrice_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "采购单价"
                }
              ],
              "FieldName": "FPURPRICE_CMK",
              "PropertyName": "FPurPrice_CMK",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FSalePrice_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "零售价"
                }
              ],
              "FieldName": "FSALEPRICE_CMK",
              "PropertyName": "FSalePrice_CMK",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FVIPPrice_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "会员价"
                }
              ],
              "FieldName": "FVIPPRICE_CMK",
              "PropertyName": "FVIPPrice_CMK",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FPointsRate_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "积分比率"
                }
              ],
              "FieldName": "FPOINTSRATE_CMK",
              "PropertyName": "FPointsRate_CMK",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FImgFile_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "图片(文件服务器)"
                }
              ],
              "FieldName": "FIMGFILE_CMK",
              "PropertyName": "FImgFile_CMK",
              "FieldType": 231,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 60015,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0"
            },
            {
              "Key": "FShoppeID_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "所属专柜"
                }
              ],
              "FieldName": "FSHOPPEID_CMK",
              "PropertyName": "FShoppeID_CMK",
              "FieldType": 127,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_BD_ShoppeInfo",
              "LookUpObjectID": "54ee752f-8c3e-bf15-11e6-6e982d297af2",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FLSProPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "门店供货价"
                }
              ],
              "FieldName": "FPROPRICE",
              "PropertyName": "FProPrice",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FMaterialSource",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "商品来源"
                }
              ],
              "FieldName": "FMATERIALSOURCE",
              "PropertyName": "FMaterialSource",
              "FieldType": 127,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_HW_MaterialSource",
              "LookUpObjectID": "c8215876-015f-bac7-11e7-96d6ce33abff",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FIsControlSal",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否按区间价控制销售"
                }
              ],
              "FieldName": "FISCONTROLSAL",
              "PropertyName": "IsControlSal",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FUpPercent",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "上调百分比"
                }
              ],
              "FieldName": "FUPPERCENT",
              "PropertyName": "UpPercent",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FLowerPercent",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "下调百分比"
                }
              ],
              "FieldName": "FLOWERPERCENT",
              "PropertyName": "LowerPercent",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FCalculateBase",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "计算基数"
                }
              ],
              "FieldName": "FCALCULATEBASE",
              "PropertyName": "CalculateBase",
              "FieldType": 167,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "bcfbb980-be1b-4bca-bd3a-ebf6f33f6c50",
              "Extends": [
                {
                  "Value": "0",
                  "Caption": "最新入库价",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "实际成本",
                  "Seq": 1,
                  "Invalid": true
                },
                {
                  "Value": "3",
                  "Caption": "最新入库成本",
                  "Seq": 3,
                  "Invalid": true
                },
                {
                  "Value": "2",
                  "Caption": "参考成本",
                  "Seq": 2,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FMaxSalPrice_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最高销售价"
                }
              ],
              "FieldName": "FMAXSALPRICE_CMK",
              "PropertyName": "MaxSalPrice_CMK",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FMinSalPrice_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最低销售价"
                }
              ],
              "FieldName": "FMINSALPRICE_CMK",
              "PropertyName": "MinSalPrice_CMK",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FIsAutoRemove",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "组装商品退货是否自动拆卸"
                }
              ],
              "FieldName": "FISAUTOREMOVE",
              "PropertyName": "IsAutoRemove",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsMailVirtual",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "快递费虚拟商品"
                }
              ],
              "FieldName": "FISMAILVIRTUAL",
              "PropertyName": "IsMailVirtual",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsFreeSend",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否包邮"
                }
              ],
              "FieldName": "FISFREESEND",
              "PropertyName": "IsFreeSend",
              "FieldType": 167,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "7552ee74-d0ed-4989-a118-c335b5e87a30",
              "Extends": [
                {
                  "Value": "0",
                  "Caption": "包邮",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "运费模板",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FPriceType",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "物流计价方式"
                }
              ],
              "FieldName": "FPRICETYPE",
              "PropertyName": "PriceType",
              "FieldType": 167,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "a50dea21-25bc-4be9-8309-bd2865aa8a71",
              "Extends": [
                {
                  "Value": "1",
                  "Caption": "按重量",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "0",
                  "Caption": "按件",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "2",
                  "Caption": "按体积",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "3",
                  "Caption": "按价格",
                  "Seq": 3,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FLogisticsCount",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "物流计量"
                }
              ],
              "FieldName": "FLOGISTICSCOUNT",
              "PropertyName": "LogisticsCount",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FRequestMinPackQty",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "零售最小包装量"
                }
              ],
              "FieldName": "FREQUESTMINPACKQTY",
              "PropertyName": "RequestMinPackQty",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FMinRequestQty",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "门店最低要货量"
                }
              ],
              "FieldName": "FMINREQUESTQTY",
              "PropertyName": "MinRequestQty",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FRetailUnitID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "零售单位"
                }
              ],
              "FieldName": "FRETAILUNITID",
              "PropertyName": "RetailUnitID",
              "FieldType": 127,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FIsPrinttAg",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否打印"
                }
              ],
              "FieldName": "FISPRINTTAG",
              "PropertyName": "IsPrinttAg",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsAccessory",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否辅料"
                }
              ],
              "FieldName": "FISACCESSORY",
              "PropertyName": "FIsAutoRemove1",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FTimeUnit",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "计时单位"
                }
              ],
              "FieldName": "FTIMEUNIT",
              "PropertyName": "FTimeUnit",
              "FieldType": 167,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "01a42c09-912b-4697-9c1e-6e732f55809a",
              "Extends": [
                {
                  "Value": "M",
                  "Caption": "分",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "H",
                  "Caption": "时",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "D",
                  "Caption": "日",
                  "Seq": 2,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "H",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FMinRentDura",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最低租赁时长"
                }
              ],
              "FieldName": "FMINRENTDURA",
              "PropertyName": "FMinRentDura",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FRentBeginPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "租赁起步价"
                }
              ],
              "FieldName": "FRENTBEGINPRICE",
              "PropertyName": "FRentBeginPrice",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FPricingStep",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "计价步长"
                }
              ],
              "FieldName": "FPRICINGSTEP",
              "PropertyName": "FPricingStep",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FRentStepPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "租赁步长单价"
                }
              ],
              "FieldName": "FRENTSTEPPRICE",
              "PropertyName": "FRentStepPrice",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FRentFreeDura",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "免租时长"
                }
              ],
              "FieldName": "FRENTFREEDURA",
              "PropertyName": "FRentFreeDura",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FDepositAmount",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "押金金额"
                }
              ],
              "FieldName": "FDEPOSITAMOUNT",
              "PropertyName": "FDepositAmount",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 21,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FUploadSkuImage",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否上传SKU图片"
                }
              ],
              "FieldName": "FUPLOADSKUIMAGE",
              "PropertyName": "UploadSkuImage",
              "FieldType": 175,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FCMKMINDISCOUNTRATE",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "销售价格最低折扣率"
                }
              ],
              "FieldName": "FCMKMINDISCOUNTRATE",
              "PropertyName": "CMKMINDISCOUNTRATE",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FPlanPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "单位订金"
                }
              ],
              "FieldName": "FPLANPRICE",
              "PropertyName": "FPlanPrice",
              "FieldType": 106,
              "EntityKey": "FSubHeadEntity",
              "TableName": "CMK_BD_MATERIAL",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            }
          ],
          "EntityType": "SubHeadEntity",
          "SeqFieldKey": null
        },
        {
          "Id": "7a1f0835-1a5b-46e8-8f9b-227d9cfb8f0f",
          "Key": "FBarCodeEntity_CMK",
          "Name": [
            {
              "Key": 2052,
              "Value": "条形码"
            }
          ],
          "TableName": "CMK_LS_BarCode",
          "ParentKey": null,
          "EntryName": "FBarCodeEntity_CMK",
          "EntryPkFieldName": "FEntryID",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FCodeType_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "条形码类型"
                }
              ],
              "FieldName": "FCODETYPE_CMK",
              "PropertyName": "FCodeType_CMK",
              "FieldType": 167,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "8233bae9-12d0-4a26-b1a4-3ddafdc69c32",
              "Extends": [
                {
                  "Value": "1",
                  "Caption": "辅助",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "0",
                  "Caption": "默认",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FBarCode_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "条形码"
                }
              ],
              "FieldName": "FBARCODE_CMK",
              "PropertyName": "FBarCode_CMK",
              "FieldType": 231,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 100,
              "ConditionType": "0,13"
            },
            {
              "Key": "FUnitId_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "计量单位"
                }
              ],
              "FieldName": "FUNITID_CMK",
              "PropertyName": "FUnitId_CMK",
              "FieldType": 127,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FVIPCardLevel_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "会员卡级别"
                }
              ],
              "FieldName": "FVIPCARDLEVEL_CMK",
              "PropertyName": "FVIPCardLevel_CMK",
              "FieldType": 127,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_VIP_CardLevel",
              "LookUpObjectID": "005056c0-0008-9681-11e3-b1bf2f4b8700",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FPrice_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "零售价"
                }
              ],
              "FieldName": "FPRICE_CMK",
              "PropertyName": "FPrice_CMK",
              "FieldType": 106,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1,13"
            },
            {
              "Key": "FRemarks_CMK",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "备注"
                }
              ],
              "FieldName": "FREMARKS_CMK",
              "PropertyName": "FRemarks_CMK",
              "FieldType": 231,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 100,
              "ConditionType": "0,13"
            },
            {
              "Key": "FVIPPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "会员价"
                }
              ],
              "FieldName": "FPOINTSRATE_CMK",
              "PropertyName": "FVIPPrice",
              "FieldType": 106,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FProPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "门店供货价"
                }
              ],
              "FieldName": "FPROPRICE",
              "PropertyName": "FProPrice",
              "FieldType": 106,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FBarcodePlanPrice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "单位订金"
                }
              ],
              "FieldName": "FPLANPRICE",
              "PropertyName": "FBarcodePlanPrice",
              "FieldType": 106,
              "EntityKey": "FBarCodeEntity_CMK",
              "TableName": "CMK_LS_BarCode",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            }
          ],
          "EntityType": "EntryEntity",
          "SeqFieldKey": "FSeq"
        },
        {
          "Id": "1e0eb8576bec42efb8670d1bdeca4c8c",
          "Key": "FSpecialAttributeEntity",
          "Name": [
            {
              "Key": 2052,
              "Value": "规格属性列表"
            }
          ],
          "TableName": "CMK_BD_SpecialAttributeEntry",
          "ParentKey": null,
          "EntryName": "FSpecialAttributeEntity",
          "EntryPkFieldName": "FEntryID",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FSpecAttrCategoryID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "规格属性类别"
                }
              ],
              "FieldName": "FSPECATTRCATEGORYID",
              "PropertyName": "FSpecAttrCategoryID",
              "FieldType": 127,
              "EntityKey": "FSpecialAttributeEntity",
              "TableName": "CMK_BD_SpecialAttributeEntry",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_HuaWei_SpecAttrCategory",
              "LookUpObjectID": "00505689-00b6-80d2-11e8-841bdd2502dd",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FSpecialAttributeID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "规格属性"
                }
              ],
              "FieldName": "FSPECIALATTRIBUTEID",
              "PropertyName": "FSpecialAttributeID",
              "FieldType": 127,
              "EntityKey": "FSpecialAttributeEntity",
              "TableName": "CMK_BD_SpecialAttributeEntry",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "CMK_HuaWei_SpecialAttribute",
              "LookUpObjectID": "00505689-00b6-80d2-11e8-8a26335ca6b8",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            }
          ],
          "EntityType": "EntryEntity",
          "SeqFieldKey": "FSeq"
        },
        {
          "Id": "6ef19af7-ccf0-48c7-8c7d-e86261a5b0ab",
          "Key": "SubHeadEntity",
          "Name": [
            {
              "Key": 2052,
              "Value": "基本"
            }
          ],
          "TableName": "t_BD_MaterialBase",
          "ParentKey": null,
          "EntryName": "MaterialBase",
          "EntryPkFieldName": "FEntryId",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FErpClsID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "物料属性"
                }
              ],
              "FieldName": "FERPCLSID",
              "PropertyName": "ErpClsID",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "ac14913e-bd72-416d-a50b-2c7432bbff63",
              "Extends": [
                {
                  "Value": "10",
                  "Caption": "资产",
                  "Seq": 5,
                  "Invalid": false
                },
                {
                  "Value": "9",
                  "Caption": "配置",
                  "Seq": 4,
                  "Invalid": false
                },
                {
                  "Value": "2",
                  "Caption": "自制",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "11",
                  "Caption": "费用",
                  "Seq": 6,
                  "Invalid": false
                },
                {
                  "Value": "12",
                  "Caption": "模型",
                  "Seq": 9,
                  "Invalid": false
                },
                {
                  "Value": "5",
                  "Caption": "虚拟",
                  "Seq": 6,
                  "Invalid": false
                },
                {
                  "Value": "7",
                  "Caption": "一次性",
                  "Seq": 8,
                  "Invalid": false
                },
                {
                  "Value": "13",
                  "Caption": "产品系列",
                  "Seq": 10,
                  "Invalid": false
                },
                {
                  "Value": "3",
                  "Caption": "委外",
                  "Seq": 3,
                  "Invalid": false
                },
                {
                  "Value": "4",
                  "Caption": "特征",
                  "Seq": 5,
                  "Invalid": false
                },
                {
                  "Value": "6",
                  "Caption": "服务",
                  "Seq": 7,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "外购",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FIsInventory",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许库存"
                }
              ],
              "FieldName": "FISINVENTORY",
              "PropertyName": "IsInventory",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "True",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsSale",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许销售"
                }
              ],
              "FieldName": "FISSALE",
              "PropertyName": "IsSale",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "True",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsAsset",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许转资产"
                }
              ],
              "FieldName": "FISASSET",
              "PropertyName": "IsAsset",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsSubContract",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许委外"
                }
              ],
              "FieldName": "FISSUBCONTRACT",
              "PropertyName": "IsSubContract",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsProduce",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许生产"
                }
              ],
              "FieldName": "FISPRODUCE",
              "PropertyName": "IsProduce",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsPurchase",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许采购"
                }
              ],
              "FieldName": "FISPURCHASE",
              "PropertyName": "IsPurchase",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "True",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsRealTimeAccout",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "即时核算"
                }
              ],
              "FieldName": "FISREALTIMEACCOUT",
              "PropertyName": "IsRealTimeAccout",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FBaseUnitId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "基本单位"
                }
              ],
              "FieldName": "FBASEUNITID",
              "PropertyName": "BaseUnitId",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "Pcs",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FTaxType",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "税分类"
                }
              ],
              "FieldName": "FTAXTYPE",
              "PropertyName": "TaxType",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 30,
              "MustInput": 0,
              "LookUpObjectFormId": "BOS_ASSISTANTDATA_SELECT",
              "LookUpObjectID": "2e863689e23a4d42971937f980c9b702",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "WLDSFL01_SYS",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "RelatedBaseDataFlexGroupField": "FCategoryID",
              "RelatedBDFlexGroupLinkField": "",
              "RelatedBDFlexItemLinkField": "BD_FLEXVALUESDETAIL",
              "FlexDisplayFormat": 1,
              "FlexFields": [],
              "Key": "FTypeID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "物料分类"
                }
              ],
              "FieldName": "FTYPEID",
              "PropertyName": "TypeID",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 60523,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0"
            },
            {
              "Key": "FCategoryID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "存货类别"
                }
              ],
              "FieldName": "FCATEGORYID",
              "PropertyName": "CategoryID",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_MATERIALCATEGORY",
              "LookUpObjectID": "50f08a96-fbbd-4194-b920-c8190370c357",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FTaxRateId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "默认税率"
                }
              ],
              "FieldName": "FTAXRATEID",
              "PropertyName": "TaxRateId",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_TaxRate",
              "LookUpObjectID": "1271c66b-c793-493d-8039-d2d2b0caa7d2",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "SL02_SYS",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FBARCODE",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "条码"
                }
              ],
              "FieldName": "FBARCODE",
              "PropertyName": "BARCODE",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0"
            },
            {
              "Key": "FWEIGHTUNITID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "重量单位"
                }
              ],
              "FieldName": "FWEIGHTUNITID",
              "PropertyName": "WEIGHTUNITID",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "kg",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FVOLUMEUNITID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "尺寸单位"
                }
              ],
              "FieldName": "FVOLUMEUNITID",
              "PropertyName": "VOLUMEUNITID",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "m",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FGROSSWEIGHT",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "毛重"
                }
              ],
              "FieldName": "FGROSSWEIGHT",
              "PropertyName": "GROSSWEIGHT",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FNETWEIGHT",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "净重"
                }
              ],
              "FieldName": "FNETWEIGHT",
              "PropertyName": "NETWEIGHT",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FLENGTH",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "长"
                }
              ],
              "FieldName": "FLENGTH",
              "PropertyName": "LENGTH",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FVOLUME",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "体积"
                }
              ],
              "FieldName": "FVOLUME",
              "PropertyName": "VOLUME",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FWIDTH",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "宽"
                }
              ],
              "FieldName": "FWIDTH",
              "PropertyName": "WIDTH",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FHEIGHT",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "高"
                }
              ],
              "FieldName": "FHEIGHT",
              "PropertyName": "HEIGHT",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FCONFIGTYPE",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "配置生产"
                }
              ],
              "FieldName": "FCONFIGTYPE",
              "PropertyName": "CONFIGTYPE",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "dcbb6591-3878-49a9-81f8-5ca2dab043e8",
              "Extends": [
                {
                  "Value": "A",
                  "Caption": "自制生产",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "B",
                  "Caption": "委外加工",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FSuite",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "套件"
                }
              ],
              "FieldName": "FSUITE",
              "PropertyName": "Suite",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "e37add02-a3c4-41fe-a30f-f9c99f652118",
              "Extends": [
                {
                  "Value": "1",
                  "Caption": "是",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "0",
                  "Caption": "否",
                  "Seq": 0,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FCostPriceRate",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "结算成本价加减价比例(%)"
                }
              ],
              "FieldName": "FCOSTPRICERATE",
              "PropertyName": "CostPriceRate",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FNameEn",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "英文名称"
                }
              ],
              "FieldName": "FNAMEEN",
              "PropertyName": "FNameEn",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 255,
              "ConditionType": "0"
            },
            {
              "Key": "FSysModel",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "制式"
                }
              ],
              "FieldName": "FSYSMODEL",
              "PropertyName": "FSysModel",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 255,
              "ConditionType": "0"
            },
            {
              "Key": "FColor",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "颜色"
                }
              ],
              "FieldName": "FCOLOR",
              "PropertyName": "FColor",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 255,
              "ConditionType": "0"
            },
            {
              "Key": "FSpreadName",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "传播名"
                }
              ],
              "FieldName": "FSPREADNAME",
              "PropertyName": "FSpreadName",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 1,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 255,
              "ConditionType": "0"
            },
            {
              "Key": "FMAKEINVOICEPARTY",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "开票方"
                }
              ],
              "FieldName": "FMAKEINVOICEPARTY",
              "PropertyName": "FMAKEINVOICEPARTY",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "b38d05d1-4469-49de-9bf6-7c6fd0df0bb6",
              "Extends": [
                {
                  "Value": "0",
                  "Caption": "店内开票",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "供应商开票",
                  "Seq": 0,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FFeatureItem",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "特征件子项"
                }
              ],
              "FieldName": "FFEATUREITEM",
              "PropertyName": "FeatureItem",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "c39dc75d-074a-4286-8d81-1137d6732d07",
              "Extends": [
                {
                  "Value": "1",
                  "Caption": "单选",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "2",
                  "Caption": "多选",
                  "Seq": 2,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FUseOrgId1",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "使用组织"
                }
              ],
              "FieldName": "FUSEORGID",
              "PropertyName": "UseOrgId1",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 7,
              "MustInput": 0,
              "LookUpObjectFormId": "ORG_Organizations",
              "LookUpObjectID": "3f8da3f4-fe84-4456-9548-7c2c38b7c57f",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,20"
            },
            {
              "Key": "FIsChange",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "是否变更中"
                }
              ],
              "FieldName": "FISCHANGE",
              "PropertyName": "IsChange",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity",
              "TableName": "t_BD_MaterialBase",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "7"
            }
          ],
          "EntityType": "SubHeadEntity",
          "SeqFieldKey": null
        },
        {
          "Id": "55d0820a-70b0-4fd8-8dc1-dfba72edb715",
          "Key": "SubHeadEntity1",
          "Name": [
            {
              "Key": 2052,
              "Value": "库存"
            }
          ],
          "TableName": "t_BD_MaterialStock",
          "ParentKey": null,
          "EntryName": "MaterialStock",
          "EntryPkFieldName": "FEntryId",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FStoreUnitID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "库存单位"
                }
              ],
              "FieldName": "FSTOREUNITID",
              "PropertyName": "StoreUnitID",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FAuxUnitID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "辅助单位"
                }
              ],
              "FieldName": "FAUXUNITID",
              "PropertyName": "AuxUnitID",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FStockId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "仓库"
                }
              ],
              "FieldName": "FSTOCKID",
              "PropertyName": "StockId",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_STOCK",
              "LookUpObjectID": "6c2607c8-efed-4047-b463-a10b4f054a7a",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FIsLockStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "可锁库"
                }
              ],
              "FieldName": "FISLOCKSTOCK",
              "PropertyName": "IsLockStock",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "True",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FBatchRuleID",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "批号编码规则"
                }
              ],
              "FieldName": "FBATCHRULEID",
              "PropertyName": "BatchRuleID",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_LotCodeRule",
              "LookUpObjectID": "1d90e9f2-8332-4f61-996c-df52f7fe89a1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FExpUnit",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "保质期单位"
                }
              ],
              "FieldName": "FEXPUNIT",
              "PropertyName": "ExpUnit",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "1f931eb0-57ee-4bd7-aa4d-f19d28a72426",
              "Extends": [
                {
                  "Value": "D",
                  "Caption": "日",
                  "Seq": 0,
                  "Invalid": false
                },
                {
                  "Value": "M",
                  "Caption": "月",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "Y",
                  "Caption": "年",
                  "Seq": 2,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "RelatedBaseDataFlexGroupField": "FStockId",
              "RelatedBDFlexGroupLinkField": "FLocationScheme",
              "RelatedBDFlexItemLinkField": "BD_FLEXVALUESDETAIL",
              "FlexDisplayFormat": 1,
              "FlexFields": [],
              "Key": "FStockPlaceId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "仓位"
                }
              ],
              "FieldName": "FSTOCKPLACEID",
              "PropertyName": "StockPlaceId",
              "FieldType": 231,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 60523,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 50,
              "ConditionType": "0"
            },
            {
              "Key": "FOnlineLife",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "在架寿命期"
                }
              ],
              "FieldName": "FONLINELIFE",
              "PropertyName": "OnlineLife",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 3,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FExpPeriod",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "保质期"
                }
              ],
              "FieldName": "FEXPPERIOD",
              "PropertyName": "ExpPeriod",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 3,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FStoreURNum",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "库存单位换算率分子"
                }
              ],
              "FieldName": "FSTOREURNUM",
              "PropertyName": "StoreURNum",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FStoreURNom",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "库存单位换算率分母"
                }
              ],
              "FieldName": "FSTOREURNOM",
              "PropertyName": "StoreURNom",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FIsBatchManage",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用批号管理"
                }
              ],
              "FieldName": "FISBATCHMANAGE",
              "PropertyName": "IsBatchManage",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsKFPeriod",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用保质期管理"
                }
              ],
              "FieldName": "FISKFPERIOD",
              "PropertyName": "IsKFPeriod",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsExpParToFlot",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "批号附属信息"
                }
              ],
              "FieldName": "FISEXPPARTOFLOT",
              "PropertyName": "IsExpParToFlot",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsCycleCounting",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用盘点周期"
                }
              ],
              "FieldName": "FISCYCLECOUNTING",
              "PropertyName": "IsCycleCounting",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "False",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsMustCounting",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "必盘"
                }
              ],
              "FieldName": "FISMUSTCOUNTING",
              "PropertyName": "IsMustCounting",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "False",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FCurrencyId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "币别"
                }
              ],
              "FieldName": "FCURRENCYID",
              "PropertyName": "CurrencyId",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_Currency",
              "LookUpObjectID": "e406d5f5-2eab-4285-8fca-6b2bca1484a4",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FRefCost",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "参考成本"
                }
              ],
              "FieldName": "FREFCOST",
              "PropertyName": "RefCost",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 20,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "0",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FCountCycle",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "盘点周期单位"
                }
              ],
              "FieldName": "FCOUNTCYCLE",
              "PropertyName": "CountCycle",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 9,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "42c8afff-7c5c-424d-b4de-6cb6233d2895",
              "Extends": [
                {
                  "Value": "2",
                  "Caption": "月",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "周",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FCountDay",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "盘点周期"
                }
              ],
              "FieldName": "FCOUNTDAY",
              "PropertyName": "CountDay",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 3,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FIsSNManage",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "库存管理"
                }
              ],
              "FieldName": "FISSNMANAGE",
              "PropertyName": "IsSNManage",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FSNCodeRule",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "序列号编码规则"
                }
              ],
              "FieldName": "FSNCODERULE",
              "PropertyName": "SNCodeRule",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_LotCodeRule",
              "LookUpObjectID": "1d90e9f2-8332-4f61-996c-df52f7fe89a1",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FSNUnit",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "序列号单位"
                }
              ],
              "FieldName": "FSNUNIT",
              "PropertyName": "SNUnit",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 13,
              "MustInput": 0,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FSafeStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "安全库存（基本单位）"
                }
              ],
              "FieldName": "FSAFESTOCK",
              "PropertyName": "SafeStock",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1,13"
            },
            {
              "Key": "FReOrderGood",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "再订货点（基本单位）"
                }
              ],
              "FieldName": "FREORDERGOOD",
              "PropertyName": "ReOrderGood",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1,13"
            },
            {
              "Key": "FMinStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最小库存（基本单位）"
                }
              ],
              "FieldName": "FMINSTOCK",
              "PropertyName": "MinStock",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1,13"
            },
            {
              "Key": "FMaxStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最大库存（基本单位）"
                }
              ],
              "FieldName": "FMAXSTOCK",
              "PropertyName": "MaxStock",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1,13"
            },
            {
              "Key": "FUnitConvertDir",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "换算方向"
                }
              ],
              "FieldName": "FUNITCONVERTDIR",
              "PropertyName": "UnitConvertDir",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "4a5beb5a-0205-4ebd-bb3e-28724032e655",
              "Extends": [
                {
                  "Value": "2",
                  "Caption": "辅助单位-->库存单位",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "库存单位-->辅助单位",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FIsEnableMinStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用最小库存"
                }
              ],
              "FieldName": "FISENABLEMINSTOCK",
              "PropertyName": "IsEnableMinStock",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsEnableSafeStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用安全库存"
                }
              ],
              "FieldName": "FISENABLESAFESTOCK",
              "PropertyName": "IsEnableSafeStock",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsEnableMaxStock",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用最大库存"
                }
              ],
              "FieldName": "FISENABLEMAXSTOCK",
              "PropertyName": "IsEnableMaxStock",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FIsEnableReOrder",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "启用再订货点"
                }
              ],
              "FieldName": "FISENABLEREORDER",
              "PropertyName": "IsEnableReOrder",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FEconReOrderQty",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "经济订货批量（基本单位）"
                }
              ],
              "FieldName": "FECONREORDERQTY",
              "PropertyName": "EconReOrderQty",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 22,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1,13"
            },
            {
              "Key": "FIsSNPRDTracy",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "生产追溯"
                }
              ],
              "FieldName": "FISSNPRDTRACY",
              "PropertyName": "IsSNPRDTracy",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "False",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FSNGenerateTime",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "序列号生成时机"
                }
              ],
              "FieldName": "FSNCREATETIME",
              "PropertyName": "SNGenerateTime",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "05590654-0c1b-4519-907f-ef1a4eb68761",
              "Extends": [
                {
                  "Value": "2",
                  "Caption": "预先生成",
                  "Seq": 2,
                  "Invalid": false
                },
                {
                  "Value": "1",
                  "Caption": "自动生成",
                  "Seq": 1,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FSNManageType",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "业务范围"
                }
              ],
              "FieldName": "FSNMANAGETYPE",
              "PropertyName": "SNManageType",
              "FieldType": 167,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 9,
              "MustInput": 1,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": "da47cbe9-6e22-4896-9215-19dd0c4b1262",
              "Extends": [
                {
                  "Value": "1",
                  "Caption": "管理每个事物的序列号",
                  "Seq": 1,
                  "Invalid": false
                },
                {
                  "Value": "2",
                  "Caption": "仅管理发货序列号",
                  "Seq": 2,
                  "Invalid": false
                }
              ],
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "1",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "5"
            },
            {
              "Key": "FBoxStandardQty",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "单箱标准数量"
                }
              ],
              "FieldName": "FBOXSTANDARDQTY",
              "PropertyName": "BoxStandardQty",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FUseOrgId2",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "使用组织"
                }
              ],
              "FieldName": "FUSEORGID",
              "PropertyName": "UseOrgId2",
              "FieldType": 127,
              "EntityKey": "SubHeadEntity1",
              "TableName": "t_BD_MaterialStock",
              "ElementType": 7,
              "MustInput": 0,
              "LookUpObjectFormId": "ORG_Organizations",
              "LookUpObjectID": "3f8da3f4-fe84-4456-9548-7c2c38b7c57f",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "0,20"
            }
          ],
          "EntityType": "SubHeadEntity",
          "SeqFieldKey": null
        },
        {
          "Id": "fd5bc6f4-d177-479b-8ab8-853c8536a97f",
          "Key": "SubHeadEntity2",
          "Name": [
            {
              "Key": 2052,
              "Value": "销售"
            }
          ],
          "TableName": "t_BD_MaterialSale",
          "ParentKey": null,
          "EntryName": "MaterialSale",
          "EntryPkFieldName": "FEntryId",
          "PkFieldType": "System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089",
          "Fields": [
            {
              "Key": "FIsATPCheck",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "ATP检查"
                }
              ],
              "FieldName": "FISATPCHECK",
              "PropertyName": "IsATPCheck",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity2",
              "TableName": "t_BD_MaterialSale",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FSalePriceUnitId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "销售计价单位"
                }
              ],
              "FieldName": "FSALEPRICEUNITID",
              "PropertyName": "SalePriceUnitId",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity2",
              "TableName": "t_BD_MaterialSale",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FSaleUnitId",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "销售单位"
                }
              ],
              "FieldName": "FSALEUNITID",
              "PropertyName": "SaleUnitId",
              "FieldType": 56,
              "EntityKey": "SubHeadEntity2",
              "TableName": "t_BD_MaterialSale",
              "ElementType": 13,
              "MustInput": 1,
              "LookUpObjectFormId": "BD_UNIT",
              "LookUpObjectID": "e6213815-6b93-4cff-83bf-f26f807b7f4d",
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "0"
            },
            {
              "Key": "FIsInvoice",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "可开票"
                }
              ],
              "FieldName": "FISINVOICE",
              "PropertyName": "IsInvoice",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity2",
              "TableName": "t_BD_MaterialSale",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": true,
              "IsEditLock": true,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FMaxQty",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最大批量"
                }
              ],
              "FieldName": "FMAXQTY",
              "PropertyName": "MaxQty",
              "FieldType": 106,
              "EntityKey": "SubHeadEntity2",
              "TableName": "t_BD_MaterialSale",
              "ElementType": 2,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "100000",
              "IsViewVisible": false,
              "IsEditVisible": false,
              "IsNewVisible": false,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "1"
            },
            {
              "Key": "FIsReturn",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "允许退货"
                }
              ],
              "FieldName": "FISRETURN",
              "PropertyName": "IsReturn",
              "FieldType": 175,
              "EntityKey": "SubHeadEntity2",
              "TableName": "t_BD_MaterialSale",
              "ElementType": 8,
              "MustInput": 0,
              "LookUpObjectFormId": null,
              "LookUpObjectID": null,
              "EnumObjectId": null,
              "Extends": null,
              "ControlFieldKey": null,
              "GroupFieldTableName": null,
              "DefValue": "True",
              "IsViewVisible": true,
              "IsEditVisible": true,
              "IsNewVisible": true,
              "IsNewLock": false,
              "IsEditLock": false,
              "Editlen": 0,
              "ConditionType": "7"
            },
            {
              "Key": "FMinQty",
              "Name": [
                {
                  "Key": 2052,
                  "Value": "最小批量"
                }
              ],
              "FieldName": "FMINQTY",
              "PropertyName": "MinQty",
              "FieldType
```