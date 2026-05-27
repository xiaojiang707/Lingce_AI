import { useEffect, useState } from "react";
import { Building2, KeyRound, Plus, ShieldCheck, UserPlus, Users } from "lucide-react";
import { orgApi, resourceApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const projectRoles = ["项目负责人", "测试负责人", "测试工程师", "开发负责人", "只读访客"];
const memberStatuses = ["active", "invited", "disabled"];

export default function OrganizationPage() {
  const [data, setData] = useState(null);
  const [projects, setProjects] = useState([]);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const [inviteForm, setInviteForm] = useState({ name: "", email: "", role_key: "tester", team_id: 1 });
  const [assignForm, setAssignForm] = useState({ project_id: 1, user_id: 1, project_role: "测试工程师" });

  const load = async () => {
    const [overview, projectList] = await Promise.all([orgApi.overview(), resourceApi("/projects").list()]);
    setData(overview);
    setProjects(projectList);
    if (overview.teams[0]) setInviteForm((current) => ({ ...current, team_id: overview.teams[0].id }));
    if (overview.members[0]) setAssignForm((current) => ({ ...current, user_id: overview.members[0].user_id }));
    if (projectList[0]) setAssignForm((current) => ({ ...current, project_id: projectList[0].id }));
  };

  useEffect(() => {
    load();
  }, []);

  const invite = async (event) => {
    event.preventDefault();
    await orgApi.inviteMember({ ...inviteForm, team_id: Number(inviteForm.team_id) });
    setInviteOpen(false);
    setInviteForm({ name: "", email: "", role_key: "tester", team_id: data.teams[0]?.id || 1 });
    await load();
  };

  const assign = async (event) => {
    event.preventDefault();
    await orgApi.assignProjectMember({
      project_id: Number(assignForm.project_id),
      user_id: Number(assignForm.user_id),
      project_role: assignForm.project_role,
    });
    setAssignOpen(false);
    await load();
  };

  const updateRole = async (memberId, roleKey) => {
    await orgApi.updateMemberRole(memberId, roleKey);
    await load();
  };

  const updateStatus = async (memberId, status) => {
    await orgApi.updateMemberStatus(memberId, status);
    await load();
  };

  if (!data) return <div className="text-slate-300">正在加载组织权限...</div>;

  return (
    <div>
      <PageHeader
        eyebrow="Organization"
        title="组织成员与角色权限"
        description="管理本机平台账号、团队、成员状态、组织角色、权限矩阵和项目成员关系。"
        action={
          <div className="flex gap-3">
            <button onClick={() => setAssignOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">
              <KeyRound size={17} />
              分配项目
            </button>
            <button onClick={() => setInviteOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
              <UserPlus size={17} />
              添加成员
            </button>
          </div>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[0.8fr_1.2fr]">
        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            <div className="mb-5 flex items-center gap-3">
              <div className="rounded-2xl bg-white p-2 text-slate-950">
                <Building2 size={20} />
              </div>
              <div>
                <h2 className="text-xl font-semibold text-white">{data.organization.name}</h2>
                <p className="text-sm text-slate-400">{data.organization.domain} · {data.organization.plan}</p>
              </div>
            </div>
            <div className="grid gap-3 sm:grid-cols-3 xl:grid-cols-1">
              <Metric label="团队" value={data.teams.length} />
              <Metric label="成员" value={data.members.length} />
              <Metric label="角色" value={data.roles.length} />
            </div>
          </div>

          <div className="glass rounded-[2rem] p-6">
            <div className="mb-4 flex items-center gap-2">
              <Users size={18} />
              <h2 className="text-lg font-semibold text-white">团队</h2>
            </div>
            <div className="space-y-3">
              {data.teams.map((team) => (
                <div key={team.id} className="hover-lift rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="font-medium text-white">{team.name}</div>
                  <p className="mt-2 text-sm leading-6 text-slate-400">{team.description}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            <div className="mb-4 flex items-center gap-2">
              <ShieldCheck size={18} />
              <h2 className="text-lg font-semibold text-white">成员列表</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left text-sm">
                <thead className="border-b border-white/10 text-slate-400">
                  <tr>
                    <th className="px-3 py-3">成员</th>
                    <th className="px-3 py-3">团队</th>
                    <th className="px-3 py-3">组织角色</th>
                    <th className="px-3 py-3">状态</th>
                    <th className="px-3 py-3">上次登录</th>
                  </tr>
                </thead>
                <tbody>
                  {data.members.map((member) => (
                    <tr key={member.id} className="border-b border-white/5 last:border-0">
                      <td className="px-3 py-4">
                        <div className="font-medium text-white">{member.name}</div>
                        <div className="text-xs text-slate-400">{member.email}</div>
                      </td>
                      <td className="px-3 py-4">{member.team_name}</td>
                      <td className="px-3 py-4">
                        <select value={member.role_key} onChange={(event) => updateRole(member.id, event.target.value)} className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none">
                          {data.roles.map((role) => <option key={role.key} value={role.key}>{role.name}</option>)}
                        </select>
                      </td>
                      <td className="px-3 py-4">
                        <select value={member.status} onChange={(event) => updateStatus(member.id, event.target.value)} className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none">
                          {memberStatuses.map((status) => <option key={status} value={status}>{status}</option>)}
                        </select>
                      </td>
                      <td className="px-3 py-4 text-slate-400">{member.last_login_at || "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="glass rounded-[2rem] p-6">
              <h2 className="mb-4 text-lg font-semibold text-white">角色权限矩阵</h2>
              <div className="space-y-3">
                {data.roles.map((role) => (
                  <div key={role.key} className="rounded-2xl border border-white/10 bg-black/20 p-4">
                    <div className="flex items-center justify-between gap-3">
                      <div className="font-medium text-white">{role.name}</div>
                      <StatusBadge value={role.key} />
                    </div>
                    <p className="mt-1 text-sm text-slate-400">{role.description}</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {role.permissions.split(",").map((permission) => (
                        <span key={permission} className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-2.5 py-1 text-xs text-cyan-200">
                          {permission}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass rounded-[2rem] p-6">
              <h2 className="mb-4 text-lg font-semibold text-white">项目成员</h2>
              <div className="space-y-3">
                {data.projectMembers.map((item) => (
                  <div key={item.id} className="rounded-2xl border border-white/10 bg-black/20 p-4">
                    <div className="font-medium text-white">{item.project_name}</div>
                    <p className="mt-2 text-sm text-slate-400">{item.user_name} · {item.project_role}</p>
                  </div>
                ))}
                {!data.projectMembers.length && <p className="text-sm text-slate-400">暂无项目成员分配。</p>}
              </div>
            </div>
          </div>
        </section>
      </div>

      {inviteOpen && (
        <Modal title="添加成员" onClose={() => setInviteOpen(false)}>
          <form onSubmit={invite} className="space-y-4">
            <Field label="姓名" value={inviteForm.name} onChange={(value) => setInviteForm({ ...inviteForm, name: value })} />
            <Field label="邮箱" value={inviteForm.email} onChange={(value) => setInviteForm({ ...inviteForm, email: value })} type="email" />
            <Select label="组织角色" value={inviteForm.role_key} onChange={(value) => setInviteForm({ ...inviteForm, role_key: value })} options={data.roles.map((role) => ({ label: role.name, value: role.key }))} />
            <Select label="团队" value={inviteForm.team_id} onChange={(value) => setInviteForm({ ...inviteForm, team_id: value })} options={data.teams.map((team) => ({ label: team.name, value: team.id }))} />
            <Actions onCancel={() => setInviteOpen(false)} submit="确认添加" />
          </form>
        </Modal>
      )}

      {assignOpen && (
        <Modal title="分配项目成员" onClose={() => setAssignOpen(false)}>
          <form onSubmit={assign} className="space-y-4">
            <Select label="项目" value={assignForm.project_id} onChange={(value) => setAssignForm({ ...assignForm, project_id: value })} options={projects.map((project) => ({ label: project.name, value: project.id }))} />
            <Select label="成员" value={assignForm.user_id} onChange={(value) => setAssignForm({ ...assignForm, user_id: value })} options={data.members.map((member) => ({ label: `${member.name} · ${member.email}`, value: member.user_id }))} />
            <Select label="项目角色" value={assignForm.project_role} onChange={(value) => setAssignForm({ ...assignForm, project_role: value })} options={projectRoles.map((value) => ({ label: value, value }))} />
            <Actions onCancel={() => setAssignOpen(false)} submit="确认分配" />
          </form>
        </Modal>
      )}
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-white">{value}</div>
    </div>
  );
}

function Field({ label, value, onChange, type = "text" }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <input type={type} value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" required />
    </label>
  );
}

function Select({ label, value, onChange, options }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none">
        {options.map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
    </label>
  );
}

function Actions({ onCancel, submit }) {
  return (
    <div className="flex justify-end gap-3">
      <button type="button" onClick={onCancel} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
      <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">{submit}</button>
    </div>
  );
}
