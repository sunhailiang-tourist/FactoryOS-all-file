import { useEffect, useState } from "react";
import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { getJson } from "../../../platform/apiClient";
import { ARW_STATUS_CODES } from "../../../generated/statusCodes";

export default function StatusCodesPage() {
  const [codes, setCodes] = useState<{ code: string; meaning: string }[]>([]);
  useEffect(() => {
    getJson<{ codes: { code: string; meaning: string }[] }>("/api/v1/meta/status-codes").then(
      (e) => {
        if (e.code === "ARW_OK") setCodes(e.data.codes || []);
      },
    );
  }, []);
  return (
    <PageFrame title="状态码" subtitle="真源 yaml；前端常量由生成脚本同步（SMART M4）">
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Code</TableCell>
            <TableCell>含义</TableCell>
            <TableCell>前端常量</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {codes.map((c) => (
            <TableRow key={c.code}>
              <TableCell>{c.code}</TableCell>
              <TableCell>{c.meaning}</TableCell>
              <TableCell>
                {Object.prototype.hasOwnProperty.call(ARW_STATUS_CODES, c.code) ? "✓" : "缺"}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </PageFrame>
  );
}
