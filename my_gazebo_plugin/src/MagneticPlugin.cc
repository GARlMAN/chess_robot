#include <gz/plugin/Register.hh>
#include <gz/sim/Model.hh>
#include <gz/sim/System.hh>
#include <gz/sim/Entity.hh>
#include <gz/sim/EntityComponentManager.hh>
#include <gz/sim/components/Name.hh>
#include <gz/sim/components/Link.hh>
#include <gz/sim/components/Pose.hh>
#include <gz/transport/Node.hh>
#include <gz/msgs/stringmsg.pb.h>
#include <gz/math/Pose3.hh>
#include <string>
#include <iostream>

using namespace gz;
using namespace sim;

class MagneticPlugin : public System,
                       public ISystemConfigure,
                       public ISystemPreUpdate
{
public:
    void Configure(const Entity &entity,
                   const std::shared_ptr<const sdf::Element> &,
                   EntityComponentManager &_ecm,
                   EventManager &) override
    {
        this->node.Subscribe("/magnetic/command", &MagneticPlugin::OnCommandMsg, this);
        std::cout << "[MagneticPlugin] Ready" << std::endl;
    }

    void PreUpdate(const UpdateInfo &, EntityComponentManager &_ecm) override
    {
        // Find gripper link if needed
        if (this->gripper_link == kNullEntity)
        {
            auto links = _ecm.EntitiesByComponents(components::Link(), components::Name("pen_endfactor"));
            if (!links.empty())
                this->gripper_link = *links.begin();
        }

        // Handle attach request
        if (this->attach_requested && !this->is_attached)
        {
            auto target_links = _ecm.EntitiesByComponents(components::Link(), components::Name(this->target_name));
            if (!target_links.empty() && this->gripper_link != kNullEntity)
            {
                this->target_link = *target_links.begin();
                this->CreateAttachment(_ecm);
                this->is_attached = true;
                std::cout << "[MagneticPlugin] Attached to " << this->target_name << std::endl;
            }
            this->attach_requested = false;
        }

        // Handle detach request
        if (this->detach_requested && this->is_attached)
        {
            this->is_attached = false;
            this->target_link = kNullEntity;
            std::cout << "[MagneticPlugin] Detached" << std::endl;
            this->detach_requested = false;
        }

        // Update attachment
        if (this->is_attached)
        {
            this->UpdateAttachment(_ecm);
        }
    }

private:
    void CreateAttachment(EntityComponentManager &_ecm)
    {
        auto gripper_pose = _ecm.Component<components::Pose>(this->gripper_link);
        auto target_pose = _ecm.Component<components::Pose>(this->target_link);
        
        if (gripper_pose && target_pose)
        {
            this->offset = gripper_pose->Data().Inverse() * target_pose->Data();
        }
    }

    void UpdateAttachment(EntityComponentManager &_ecm)
    {
        auto gripper_pose = _ecm.Component<components::Pose>(this->gripper_link);
        if (!gripper_pose) return;

        gz::math::Pose3d new_target_pose = gripper_pose->Data() * this->offset;
        _ecm.SetComponentData<components::Pose>(this->target_link, new_target_pose);
        _ecm.SetChanged(this->target_link, components::Pose().TypeId(),
            ComponentState::PeriodicChange);
    }

    void OnCommandMsg(const gz::msgs::StringMsg &msg)
    {
        const std::string &cmd = msg.data();
        if (cmd.rfind("attach:", 0) == 0)
        {
            this->target_name = cmd.substr(7);
            this->attach_requested = true;
        }
        else if (cmd == "detach")
        {
            this->detach_requested = true;
        }
    }

    // Member variables
    Entity gripper_link{kNullEntity};
    Entity target_link{kNullEntity};
    std::string target_name;
    gz::math::Pose3d offset;
    bool is_attached{false};
    bool attach_requested{false};
    bool detach_requested{false};
    transport::Node node;
};

GZ_ADD_PLUGIN(MagneticPlugin, System, ISystemConfigure, ISystemPreUpdate)
GZ_ADD_PLUGIN_ALIAS(MagneticPlugin, "gz::sim::systems::MagneticPlugin")
GZ_ADD_PLUGIN_ALIAS(MagneticPlugin, "magnetic_plugin")
